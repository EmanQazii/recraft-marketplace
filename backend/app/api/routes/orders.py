"""Orders (phase 14): placement from a saved plan, a listing or a product (5.2, UC-09), with
the open-order limits (5.8). Provider and buyer actions arrive in phase 15.

Anyone signed in except an admin can buy. Your own listings and products cannot be ordered
(C17), and phone numbers are shared only once an order is confirmed (D4).
"""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.guards import require_buyer
from app.db.session import get_db
from app.models import User
from app.schemas.common import Page, PageParams
from app.schemas.orders import OrderOut, OrderRole, OrderStatus, PlacementOut, PlaceOrderIn
from app.services import orders as svc

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=PlacementOut, status_code=status.HTTP_201_CREATED)
def place_order(body: PlaceOrderIn, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """Reserves the stock at once. A plan is recomputed against current stock and prices; if
    anything changed the answer is 409 STALE_PLAN with the updated plan in details.plan, and
    nothing is reserved (E5). One order per seller, all in one group. Each order is placed
    and expires after order_expiry_placed_hours unless the provider acts.

    Limits (O1): at most max_open_orders_per_buyer open orders (1 after noshow_limit orders
    expired after confirmation), and one open order per listing or product. Orders linked to
    a job do not count (C36)."""
    return svc.place(db, user, body)


@router.get("", response_model=Page[OrderOut])
def my_orders(role: OrderRole = "buying", status: list[OrderStatus] = Query(default_factory=list),
              open_only: bool = Query(default=False, alias="open"), page: PageParams = Depends(),
              user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """buying: orders you placed; selling: orders to your seller profile; crafting: product
    orders to your craftsman profile. Newest first. open=true keeps only open orders."""
    items, total = svc.list_orders(db, user, role, status, open_only, page)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/{order_id}", response_model=OrderOut)
def order_detail(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The buyer, the provider or an admin. Items are the snapshot taken at placement."""
    return svc.get_order(db, user, order_id)
