from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import (
    create_access_token,
    hash_password,
    hash_refresh_token,
    new_refresh_token,
    verify_password,
)
from app.models import RefreshToken, User
from app.schemas.auth import RegisterIn, TokenPair

# Verifying against a dummy hash for unknown emails keeps login timing uniform.
_DUMMY_HASH = hash_password("timing-equaliser-not-a-real-password")


def _now() -> datetime:
    return datetime.now(UTC)


def _issue_tokens(db: Session, user: User) -> tuple[TokenPair, RefreshToken]:
    raw = new_refresh_token()
    row = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(raw),
        expires_at=_now() + timedelta(days=get_settings().refresh_token_days),
    )
    db.add(row)
    db.flush()
    access, expires_in = create_access_token(user.id)
    return TokenPair(access_token=access, refresh_token=raw, expires_in=expires_in), row


def register(db: Session, data: RegisterIn) -> tuple[User, TokenPair]:
    user = User(
        email=data.email.lower(),
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        phone=data.phone,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise AppError("EMAIL_TAKEN") from None
    tokens, _ = _issue_tokens(db, user)
    db.commit()
    return user, tokens


def login(db: Session, email: str, password: str) -> tuple[User, TokenPair]:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is None:
        verify_password(password, _DUMMY_HASH)
        raise AppError("INVALID_CREDENTIALS")
    if not verify_password(password, user.password_hash):
        raise AppError("INVALID_CREDENTIALS")
    if not user.is_active:
        raise AppError("ACCOUNT_SUSPENDED")
    user.last_login_at = _now()
    tokens, _ = _issue_tokens(db, user)
    db.commit()
    return user, tokens


def revoke_all_tokens(db: Session, user_id: int) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=_now())
    )


def refresh(db: Session, raw_token: str) -> TokenPair:
    """Rotate: the presented token is revoked and replaced. A token that was already rotated
    being presented again means it leaked, so every token of that user is revoked."""
    row = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw_token)).with_for_update()
    )
    if row is None:
        raise AppError("REFRESH_TOKEN_INVALID")
    if row.revoked_at is not None:
        if row.replaced_by_id is not None:  # reuse of a rotated token
            revoke_all_tokens(db, row.user_id)
            db.commit()
        raise AppError("REFRESH_TOKEN_INVALID")
    if row.expires_at <= _now():
        raise AppError("REFRESH_TOKEN_INVALID")
    user = db.get(User, row.user_id)
    if user is None or not user.is_active:
        raise AppError("ACCOUNT_SUSPENDED")
    tokens, new_row = _issue_tokens(db, user)
    row.revoked_at = _now()
    row.replaced_by_id = new_row.id
    db.commit()
    return tokens


def logout(db: Session, raw_token: str) -> None:
    """Revoke one refresh token. Unknown or already revoked tokens are ignored (idempotent)."""
    row = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw_token)))
    if row is not None and row.revoked_at is None:
        row.revoked_at = _now()
        db.commit()
