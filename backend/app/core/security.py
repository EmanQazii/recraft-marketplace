"""Password hashing (Argon2), JWT access tokens and opaque refresh tokens."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import get_settings
from app.core.errors import AppError

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def create_access_token(user_id: int) -> tuple[str, int]:
    """Return (token, expires_in_seconds)."""
    s = get_settings()
    now = datetime.now(UTC)
    ttl = timedelta(minutes=s.access_token_minutes)
    payload = {"sub": str(user_id), "type": "access", "iat": now, "exp": now + ttl}
    return jwt.encode(payload, s.jwt_secret_key, algorithm=s.jwt_algorithm), int(ttl.total_seconds())


def decode_access_token(token: str) -> int:
    s = get_settings()
    try:
        payload = jwt.decode(token, s.jwt_secret_key, algorithms=[s.jwt_algorithm])
    except jwt.ExpiredSignatureError:
        raise AppError("TOKEN_EXPIRED") from None
    except jwt.PyJWTError:
        raise AppError("TOKEN_INVALID") from None
    if payload.get("type") != "access" or not str(payload.get("sub", "")).isdigit():
        raise AppError("TOKEN_INVALID")
    return int(payload["sub"])


def new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    """Only the SHA-256 of a refresh token is stored, never the token itself."""
    return hashlib.sha256(token.encode()).hexdigest()
