from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.limits import check_rate, client_ip
from app.db.session import get_db
from app.schemas.auth import AuthOut, LoginIn, RefreshIn, RegisterIn, TokenPair, UserOut
from app.services import auth as svc

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=AuthOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, request: Request, db: Session = Depends(get_db)) -> AuthOut:
    check_rate("register", client_ip(request))
    user, tokens = svc.register(db, body)
    return AuthOut(user=UserOut.model_validate(user), tokens=tokens)


@router.post("/login", response_model=AuthOut)
def login(body: LoginIn, request: Request, db: Session = Depends(get_db)) -> AuthOut:
    check_rate("login", client_ip(request), body.email.lower())
    user, tokens = svc.login(db, body.email, body.password)
    return AuthOut(user=UserOut.model_validate(user), tokens=tokens)


@router.post("/refresh", response_model=TokenPair)
def refresh(body: RefreshIn, request: Request, db: Session = Depends(get_db)) -> TokenPair:
    check_rate("refresh", client_ip(request))
    return svc.refresh(db, body.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(body: RefreshIn, db: Session = Depends(get_db)) -> Response:
    svc.logout(db, body.refresh_token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
