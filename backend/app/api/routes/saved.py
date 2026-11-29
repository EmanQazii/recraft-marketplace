"""Saved items (task 4.11): the heart icon on materials, projects, products and craftsmen."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.guards import require_buyer
from app.db.session import get_db
from app.models import User
from app.schemas.common import PageParams
from app.schemas.saved import SavedIdsOut, SavedItemOut, SavedPage, SavedType
from app.services import saved as svc

router = APIRouter(prefix="/saved", tags=["saved"])


@router.get("", response_model=SavedPage)
def list_saved(type: SavedType | None = None, page: PageParams = Depends(), user: User = Depends(require_buyer),
               db: Session = Depends(get_db)):
    """Newest first. Items that are no longer public stay, with available=false."""
    items, total = svc.list_for(db, user, page, type)
    return SavedPage(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/ids", response_model=SavedIdsOut)
def saved_ids(user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """Every saved id by type, to fill in the save icons."""
    return svc.ids_for(db, user)


@router.post("/{item_type}/{item_id}", response_model=SavedItemOut, status_code=status.HTTP_201_CREATED,
             responses={200: {"description": "Already saved"}})
def save_item(item_type: SavedType, item_id: int, response: Response, user: User = Depends(require_buyer),
              db: Session = Depends(get_db)):
    """201 when saved now, 200 when it was already saved. 404 when the item is not public."""
    item, created = svc.save(db, user, item_type, item_id)
    if not created:
        response.status_code = status.HTTP_200_OK
    return item


@router.delete("/{item_type}/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def unsave_item(item_type: SavedType, item_id: int, user: User = Depends(require_buyer),
                db: Session = Depends(get_db)):
    """Idempotent: 204 whether or not it was saved."""
    svc.unsave(db, user, item_type, item_id)
