"""Seller and craftsman activation: /sellers/me and /craftsmen/me (C2, C30)."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.guards import require_buyer
from app.db.session import get_db
from app.models import User
from app.schemas.profiles import CraftsmanProfileIn, CraftsmanProfileOut, SellerProfileIn, SellerProfileOut
from app.services import profiles as svc

sellers = APIRouter(prefix="/sellers/me", tags=["profiles"])
craftsmen = APIRouter(prefix="/craftsmen/me", tags=["profiles"])


@sellers.get("", response_model=SellerProfileOut)
def get_seller(user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    return svc.to_out(db, "seller", svc.get_own(db, user, "seller"))


@sellers.post("", response_model=SellerProfileOut, status_code=status.HTTP_201_CREATED)
def create_seller(body: SellerProfileIn, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    return svc.to_out(db, "seller", svc.create(db, user, "seller", body))


@sellers.put("", response_model=SellerProfileOut)
def update_seller(body: SellerProfileIn, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    return svc.to_out(db, "seller", svc.update(db, user, "seller", body))


@sellers.post("/submit", response_model=SellerProfileOut)
def submit_seller(user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    return svc.to_out(db, "seller", svc.submit(db, user, "seller"))


@craftsmen.get("", response_model=CraftsmanProfileOut)
def get_craftsman(user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    return svc.to_out(db, "craftsman", svc.get_own(db, user, "craftsman"))


@craftsmen.post("", response_model=CraftsmanProfileOut, status_code=status.HTTP_201_CREATED)
def create_craftsman(body: CraftsmanProfileIn, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    return svc.to_out(db, "craftsman", svc.create(db, user, "craftsman", body))


@craftsmen.put("", response_model=CraftsmanProfileOut)
def update_craftsman(body: CraftsmanProfileIn, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    return svc.to_out(db, "craftsman", svc.update(db, user, "craftsman", body))


@craftsmen.post("/submit", response_model=CraftsmanProfileOut)
def submit_craftsman(user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    return svc.to_out(db, "craftsman", svc.submit(db, user, "craftsman"))
