from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import User

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if creds is None or creds.scheme.lower() != "bearer":
        raise AppError("UNAUTHORIZED")
    user = db.get(User, decode_access_token(creds.credentials))
    if user is None:
        raise AppError("TOKEN_INVALID")
    if not user.is_active:
        raise AppError("ACCOUNT_SUSPENDED")
    return user


def get_optional_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User | None:
    """For public endpoints that do more for a signed-in user. No token means anonymous;
    a bad or expired token is still an error, so the client knows to refresh."""
    if creds is None:
        return None
    return get_current_user(creds, db)
