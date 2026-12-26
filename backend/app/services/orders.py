"""Order placement (task 5.2, UC-09) and open-order limits (5.8, O1).

Placement runs in one transaction:

1. Lock the buyer's user row, so the buyer's own placements run one at a time and the limit
   check cannot be raced.
2. Lock every listing or product row the order touches, in ascending id order (SELECT ... FOR
   UPDATE), so two placements can never deadlock and a sold unit cannot be sold twice.
3. For a plan, recompute it under those locks against current stock and prices (E5). If the
   listings, units or unit prices differ from the saved plan, nothing is written and the
   answer is 409 STALE_PLAN with the updated plan.
4. Check the limits (O1): open orders per buyer (max_open_orders_per_buyer, or 1 after
   noshow_limit orders expired after confirmation), and one open order per listing or
   product. Orders linked to a job do not count (C36).
5. Take the stock, create one order per provider under one order group, snapshot the items,
   write the first status history row and set the placed expiry.

The provider is the seller for material orders and the craftsman for product orders; the
payer is the buyer (C33). The status flow after placement, disputes and the admin's
transport fee are in order_flow; the delivery fee formula is in delivery (5.3). Quote
acceptance (6.3, services/jobs) reuses the same locks, checks and order builder.
"""

from collections import defaultdict
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.geo import Pin, haversine_km, lat_lng, pin_or_none, to_point
from app.engine.search import Seller, estimate_delivery
from app.models import (
    CraftsmanProfile,
    Dispute,
    Image,
    Job,
    Listing,
    MaterialType,
    Order,
    OrderGroup,
    OrderItem,
    OrderStatusHistory,
    PlanRun,
    Product,
    SellerProfile,
    Template,
    TransportArrangement,
    User,
)
from app.models.orders import OPEN_ORDER_STATUS
from app.schemas.common import PageParams, paginate
from app.schemas.orders import (
    DELIVERY_STATUS,
    PHONE_HIDDEN_NOTE,
    OrderItemOut,
    OrderOut,
    PlacementOut,
    PlaceOrderIn,
)
from app.schemas.plans import DestinationIn, plan_result
from app.services import delivery as delivery_svc
from app.services import images as image_svc
from app.services import listings as listing_svc
from app.services import notifications, order_flow
from app.services import products as product_svc
from app.services.planner import compute_plan, savings_visible
from app.services.plans import resolve_destination, saved_pin
from app.services.settings import get_setting

# Phones are shared from confirmation onwards (D4); confirmed_at stays set after that.
NOSHOW_FROM = ("confirmed", "ready")


def _now() -> datetime:
    return datetime.now(UTC)


# ---------- limits (O1, C36) ----------

def open_order_limit(db: Session, buyer_id: int) -> int:
    """max_open_orders_per_buyer, or 1 once the buyer has noshow_limit orders that expired
    after confirmation (not collected or not accepted in time)."""
    noshows = db.scalar(
        select(func.count(func.distinct(OrderStatusHistory.order_id)))
        .join(Order, Order.id == OrderStatusHistory.order_id)
        .where(Order.buyer_id == buyer_id, OrderStatusHistory.to_status == "expired",
               OrderStatusHistory.from_status.in_(NOSHOW_FROM)))
    if noshows >= int(get_setting(db, "noshow_limit")):
        return 1
    return int(get_setting(db, "max_open_orders_per_buyer"))


def _open_orders(buyer_id: int):
    return (select(Order.id).where(Order.buyer_id == buyer_id, Order.status.in_(OPEN_ORDER_STATUS),
                                   Order.job_id.is_(None)))


def check_limits(db: Session, buyer_id: int, new_orders: int, listing_ids: list[int], product_ids: list[int]) -> None:
    limit = open_order_limit(db, buyer_id)
    current = db.scalar(select(func.count()).select_from(_open_orders(buyer_id).subquery()))
    if current + new_orders > limit:
        raise AppError("ORDER_LIMIT_REACHED", details={"limit": limit, "open": current, "new": new_orders})
    clash = db.execute(
        select(OrderItem.listing_id, OrderItem.product_id, OrderItem.order_id)
        .where(OrderItem.order_id.in_(_open_orders(buyer_id)),
               or_(OrderItem.listing_id.in_(listing_ids or [-1]), OrderItem.product_id.in_(product_ids or [-1])))
        .order_by(OrderItem.order_id)).first()
    if clash is not None:
        key = {"listing_id": clash.listing_id} if clash.listing_id is not None else {"product_id": clash.product_id}
        raise AppError("OPEN_ORDER_EXISTS", details={**key, "order_id": clash.order_id})


# ---------- locks ----------

def _lock_buyer(db: Session, user: User) -> None:
    db.execute(select(User.id).where(User.id == user.id).with_for_update())


def lock_rows(db: Session, model, ids: list[int]) -> dict[int, Any]:
    """Locks the rows in ascending id order and returns them freshly loaded."""
    stmt = (select(model).where(model.id.in_(sorted(set(ids)))).order_by(model.id)
            .with_for_update().execution_options(populate_existing=True))
    return {row.id: row for row in db.scalars(stmt)}


# ---------- delivery (5.3) ----------

def pin_of(db: Session, model, row_id: int, column: str = "location") -> Pin | None:
    row = db.execute(select(*lat_lng(getattr(model, column))).where(model.id == row_id)).first()
    return pin_or_none(row.lat, row.lng) if row else None


def _ship_to(db: Session, user: User, body: PlaceOrderIn, plan_pin: Pin | None) -> Pin | None:
    return body.ship_to.location or plan_pin or saved_pin(db, user)


def delivery_for(db: Session, method: str, provider: SellerProfile | CraftsmanProfile, provider_pin: Pin | None,
              ship_to: Pin | None, items_deliver: bool, name: str, weight: float | None,
              longest: int | None) -> dict[str, Any]:
    """Fee, distance and transport class for one order. Pickup is free. Seller delivery uses
    the provider's base fee plus fee per km inside their radius, the same estimate the plan
    showed. Platform arranged stores the transport formula's estimate as suggested_fee; the
    fee itself stays 0 until the admin sets it from the transport queue (C43)."""
    km = None
    if provider_pin is not None and ship_to is not None:
        km = haversine_km(provider_pin, ship_to)
    if method == "pickup":
        return dict(suggested_fee=0, delivery_fee=0, distance_km=round(km, 2) if km is not None else None)
    if ship_to is None:
        raise AppError("LOCATION_REQUIRED", details={
            "reason": "Give ship_to.location, or save a location pin in your preferences, for delivery."})
    if provider_pin is None:
        raise AppError("DELIVERY_NOT_AVAILABLE", details={"provider": name, "reason": "The provider has no pin."})
    platform = delivery_svc.platform_estimate(db, weight, km, longest)
    if method == "platform_arranged":
        return dict(suggested_fee=platform.fee, delivery_fee=0, distance_km=round(km, 2),
                    transport_class=platform.transport_class)
    est = estimate_delivery(Seller(provider.id, name, km, provider.offers_delivery, provider.delivery_radius_km,
                                   provider.delivery_base_fee, provider.delivery_fee_per_km), items_deliver)
    if est.method != "seller_delivery":
        raise AppError("DELIVERY_NOT_AVAILABLE", details={"provider": name, "reason": est.reason})
    return dict(suggested_fee=est.fee, delivery_fee=est.fee, distance_km=round(km, 2),
                transport_class=platform.transport_class)


# ---------- building orders ----------

def new_order(db: Session, buyer_id: int, group: OrderGroup, *, order_type: str,
              provider: SellerProfile | CraftsmanProfile, delivery: dict[str, Any], method: str,
              items: list[OrderItem], weight: float | None, ship_to: Pin | None, ship_to_address: str | None,
              buyer_note: str | None, payer_id: int | None = None, job_id: int | None = None,
              actor_type: str = "buyer") -> Order:
    """One placed order with its items, first history row and placed expiry. The payer is the
    buyer unless given: a job-linked order for craftsman-sourced material is paid by the
    craftsman (C33)."""
    items_total = sum(i.line_total for i in items)
    hours = int(get_setting(db, "order_expiry_placed_hours"))
    order = Order(
        group_id=group.id, order_type=order_type, buyer_id=buyer_id, payer_id=payer_id or buyer_id,
        seller_id=provider.id if order_type == "material" else None,
        craftsman_id=provider.id if order_type == "product" else None, job_id=job_id,
        status="placed", delivery_method=method, ship_to_location=to_point(ship_to),
        ship_to_address=ship_to_address, weight_kg=round(weight, 2) if weight is not None else None,
        items_total=items_total, total=items_total + delivery["delivery_fee"],
        expires_at=_now() + timedelta(hours=hours), buyer_note=buyer_note,
        commission_percent=get_setting(db, "commission_percent"), **delivery,
    )
    db.add(order)
    db.flush()
    for item in items:
        item.order_id = order.id
    db.add_all(items)
    db.add(OrderStatusHistory(order_id=order.id, from_status=None, to_status="placed", actor_type=actor_type,
                              actor_id=buyer_id))
    if method == "platform_arranged":
        db.add(TransportArrangement(order_id=order.id, status="pending"))  # the admin queue (5.11)
    notifications.order_placed(db, order)
    return order


def listing_item(listing: Listing, qty: int) -> OrderItem:
    return OrderItem(listing_id=listing.id, title=listing.title, quantity=qty, unit_price=listing.price,
                     line_total=qty * listing.price, length_mm=listing.length_mm, width_mm=listing.width_mm,
                     thickness_mm=listing.thickness_mm, grade=listing.grade)


def listing_weight(db: Session, listing: Listing, qty: int) -> float | None:
    density = db.scalar(select(MaterialType.density_kg_m3).where(MaterialType.id == listing.material_type_id))
    w = listing_svc.weight_kg(listing, density)
    return None if w is None else w * qty


def longest(listings: list[Listing]) -> int | None:
    return delivery_svc.longest_side(*(d for x in listings for d in (x.length_mm, x.width_mm, x.thickness_mm)))


def sellers_of(db: Session, ids: set[int]) -> dict[int, tuple[SellerProfile, User]]:
    rows = db.execute(select(SellerProfile, User).join(User, User.id == SellerProfile.user_id)
                      .where(SellerProfile.id.in_(ids)))
    return {s.id: (s, u) for s, u in rows}


def check_listing(listing: Listing | None, seller: SellerProfile | None, owner: User | None, user: User,
                   qty: int, listing_id: int) -> None:
    if listing is None or seller is None or owner is None:
        raise AppError("NOT_FOUND", details={"listing_id": listing_id})
    if owner.id == user.id:
        raise AppError("SELF_DEALING", details={"action": "buy_listing"})
    if seller.status != "approved" or not owner.is_active:
        raise AppError("ITEM_UNAVAILABLE", details={"listing_id": listing.id, "reason": "seller_unavailable"})
    if listing.status != "active" or listing.quantity < qty:
        raise AppError("ITEM_UNAVAILABLE", details={"listing_id": listing.id, "status": listing.status,
                                                    "available": listing.quantity, "asked": qty})


# ---------- placement ----------

def place(db: Session, user: User, body: PlaceOrderIn) -> PlacementOut:
    _lock_buyer(db, user)
    try:
        if body.plan_id is not None:
            group, orders = _place_plan(db, user, body)
        elif body.listing_id is not None:
            group, orders = _place_listing(db, user, body)
        else:
            group, orders = _place_product(db, user, body)
        db.commit()
    except Exception:
        db.rollback()
        raise
    outs = [order_out(db, user, o) for o in orders]
    return PlacementOut(group_id=group.id, plan_id=group.plan_run_id, orders=outs, total=sum(o.total for o in outs))


def _place_listing(db: Session, user: User, body: PlaceOrderIn) -> tuple[OrderGroup, list[Order]]:
    qty = body.quantity
    listing = lock_rows(db, Listing, [body.listing_id]).get(body.listing_id)
    seller, owner = (None, None)
    if listing is not None:
        seller, owner = sellers_of(db, {listing.seller_id})[listing.seller_id]
    check_listing(listing, seller, owner, user, qty, body.listing_id)
    if body.expected_unit_price is not None and body.expected_unit_price != listing.price:
        raise AppError("PRICE_CHANGED", details={"listing_id": listing.id, "expected": body.expected_unit_price,
                                                 "price": listing.price})
    check_limits(db, user.id, 1, [listing.id], [])
    ship_to = _ship_to(db, user, body, None)
    weight = listing_weight(db, listing, qty)
    delivery = delivery_for(db, body.delivery_method, seller, pin_of(db, Listing, listing.id), ship_to,
                         listing.delivery_available, seller.business_name, weight, longest([listing]))
    item = listing_item(listing, qty)
    listing_svc.take_stock(db, listing, qty, user.id)
    group = OrderGroup(buyer_id=user.id)
    db.add(group)
    db.flush()
    order = new_order(db, user.id, group, order_type="material", provider=seller, delivery=delivery,
                      method=body.delivery_method, items=[item], weight=weight, ship_to=ship_to,
                      ship_to_address=body.ship_to.address, buyer_note=body.buyer_note)
    return group, [order]


def _place_product(db: Session, user: User, body: PlaceOrderIn) -> tuple[OrderGroup, list[Order]]:
    qty = body.quantity
    product = lock_rows(db, Product, [body.product_id]).get(body.product_id)
    if product is None:
        raise AppError("NOT_FOUND", details={"product_id": body.product_id})
    craftsman = db.get(CraftsmanProfile, product.craftsman_id)
    owner = db.get(User, craftsman.user_id)
    if owner.id == user.id:
        raise AppError("SELF_DEALING", details={"action": "buy_product"})
    if craftsman.status != "approved" or not owner.is_active:
        raise AppError("ITEM_UNAVAILABLE", details={"product_id": product.id, "reason": "craftsman_unavailable"})
    if product.status != "active" or product.quantity < qty:
        raise AppError("ITEM_UNAVAILABLE", details={"product_id": product.id, "status": product.status,
                                                    "available": product.quantity, "asked": qty})
    if body.expected_unit_price is not None and body.expected_unit_price != product.price:
        raise AppError("PRICE_CHANGED", details={"product_id": product.id, "expected": body.expected_unit_price,
                                                 "price": product.price})
    check_limits(db, user.id, 1, [], [product.id])
    ship_to = _ship_to(db, user, body, None)
    weight = float(product.weight_kg) * qty if product.weight_kg is not None else None
    delivery = delivery_for(db, body.delivery_method, craftsman, pin_of(db, Product, product.id), ship_to,
                         product.delivery_available, craftsman.display_name, weight,
                         delivery_svc.longest_side(product.length_mm, product.width_mm, product.height_mm))
    item = OrderItem(product_id=product.id, title=product.title, quantity=qty, unit_price=product.price,
                     line_total=qty * product.price, length_mm=product.length_mm, width_mm=product.width_mm,
                     thickness_mm=product.height_mm)
    product_svc.take_stock(db, product, qty)
    group = OrderGroup(buyer_id=user.id)
    db.add(group)
    db.flush()
    order = new_order(db, user.id, group, order_type="product", provider=craftsman, delivery=delivery,
                      method=body.delivery_method, items=[item], weight=weight, ship_to=ship_to,
                      ship_to_address=body.ship_to.address, buyer_note=body.buyer_note)
    return group, [order]


def _units_by_listing(sources: list[dict[str, Any]]) -> dict[int, tuple[int, int]]:
    """listing_id -> (units, unit_price), summed over part groups."""
    out: dict[int, tuple[int, int]] = {}
    for s in sources:
        units, _ = out.get(s["listing_id"], (0, s["unit_price"]))
        out[s["listing_id"]] = (units + s["units"], s["unit_price"])
    return out


def _place_plan(db: Session, user: User, body: PlaceOrderIn) -> tuple[OrderGroup, list[Order]]:
    run = db.get(PlanRun, body.plan_id)
    if run is None or run.user_id != user.id:
        raise AppError("NOT_FOUND", details={"plan_id": body.plan_id})
    template = db.get(Template, run.template_id)
    if template is None or template.status != "published":
        raise AppError("NOT_FOUND", details={"plan_id": run.id, "reason": "template no longer published"})
    before = _units_by_listing(run.result.get("sources", []))
    if not before:
        raise AppError("NOTHING_TO_ORDER", details={"plan_id": run.id})

    listings = lock_rows(db, Listing, list(before))  # held until commit; the recompute sees fresh rows
    plan_pin = pin_of(db, PlanRun, run.id, "destination")
    dest = resolve_destination(db, user, DestinationIn(
        destination=None if run.destination_craftsman_id else plan_pin,
        destination_craftsman_id=run.destination_craftsman_id))
    outcome = compute_plan(db, template, dict(run.params), run.quantity, destination=dest.pin, budget=run.budget,
                           user_id=user.id)
    fresh = plan_result(template, outcome, show_savings=savings_visible(db), destination=dest.out)
    after = _units_by_listing([s.model_dump() for s in fresh.sources])
    if after != before:
        changes = [{"listing_id": lid, "before": _pair(before.get(lid)), "after": _pair(after.get(lid))}
                   for lid in sorted(set(before) | set(after)) if before.get(lid) != after.get(lid)]
        raise AppError("STALE_PLAN", details={"plan_id": run.id, "changes": changes,
                                              "plan": fresh.model_dump(mode="json")})

    sellers = sellers_of(db, {listings[lid].seller_id for lid in before})
    by_seller: dict[int, list[int]] = defaultdict(list)
    for lid in sorted(before):
        check_listing(listings[lid], *sellers[listings[lid].seller_id], user, before[lid][0], lid)
        by_seller[listings[lid].seller_id].append(lid)
    check_limits(db, user.id, len(by_seller), list(before), [])

    ship_to = _ship_to(db, user, body, plan_pin if dest.craftsman_id is None else dest.pin)
    plans: list[tuple[SellerProfile, str, dict[str, Any], list[int], float | None]] = []
    for seller_id, lids in sorted(by_seller.items()):
        seller = sellers[seller_id][0]
        method = body.delivery_by_seller.get(seller_id, body.delivery_method)
        weight: float | None = 0.0
        for lid in lids:
            w = listing_weight(db, listings[lid], before[lid][0])
            weight = None if weight is None or w is None else weight + w
        delivery = delivery_for(db, method, seller, pin_of(db, SellerProfile, seller_id), ship_to,
                             all(listings[lid].delivery_available for lid in lids), seller.business_name,
                             weight, longest([listings[lid] for lid in lids]))
        plans.append((seller, method, delivery, lids, weight))

    group = OrderGroup(buyer_id=user.id, plan_run_id=run.id)
    db.add(group)
    db.flush()
    orders = []
    for seller, method, delivery, lids, weight in plans:
        items = []
        for lid in lids:
            qty = before[lid][0]
            items.append(listing_item(listings[lid], qty))
            listing_svc.take_stock(db, listings[lid], qty, user.id)
        orders.append(new_order(db, user.id, group, order_type="material", provider=seller, delivery=delivery,
                                method=method, items=items, weight=weight, ship_to=ship_to,
                                ship_to_address=body.ship_to.address, buyer_note=body.buyer_note))
    return group, orders


def _pair(v: tuple[int, int] | None) -> dict[str, int] | None:
    return None if v is None else {"units": v[0], "unit_price": v[1]}


# ---------- reading ----------

def provider_of(db: Session, order: Order) -> tuple[dict[str, Any], User]:
    if order.seller_id is not None:
        s = db.get(SellerProfile, order.seller_id)
        return dict(kind="seller", id=s.id, name=s.business_name, city=s.city), db.get(User, s.user_id)
    c = db.get(CraftsmanProfile, order.craftsman_id)
    return dict(kind="craftsman", id=c.id, name=c.display_name, city=c.city), db.get(User, c.user_id)


def workshop_user_id(db: Session, order: Order) -> int | None:
    """For a job-linked order: the user behind the job's craftsman (the material goes to
    their workshop, and they pay for craftsman-sourced material)."""
    if order.job_id is None:
        return None
    return db.scalar(select(CraftsmanProfile.user_id).join(Job, Job.craftsman_id == CraftsmanProfile.id)
                     .where(Job.id == order.job_id))


def order_out(db: Session, viewer: User, order: Order) -> OrderOut:
    db.refresh(order)
    provider, provider_user = provider_of(db, order)
    if viewer.id == order.buyer_id:
        role, other_name, other = "buyer", provider["name"], provider_user
    elif viewer.id == provider_user.id:
        role, other = "provider", db.get(User, order.buyer_id)
        other_name = other.full_name
    elif viewer.id == workshop_user_id(db, order):
        role, other_name, other = "workshop", provider["name"], provider_user
    else:
        role, other = "admin", provider_user
        other_name = provider["name"]
    visible = order.confirmed_at is not None or role == "admin"
    pin = pin_of(db, Order, order.id, "ship_to_location") if order.ship_to_location is not None else None
    items = db.scalars(select(OrderItem).where(OrderItem.order_id == order.id).order_by(OrderItem.id))
    history = db.scalars(select(OrderStatusHistory).where(OrderStatusHistory.order_id == order.id)
                         .order_by(OrderStatusHistory.created_at, OrderStatusHistory.id))
    return OrderOut(
        id=order.id, group_id=order.group_id, order_type=order.order_type, status=order.status,
        delivery_status=DELIVERY_STATUS[order.status], my_role=role, provider=provider, buyer_id=order.buyer_id,
        payer_id=order.payer_id, job_id=order.job_id, delivery_method=order.delivery_method,
        suggested_fee=order.suggested_fee, delivery_fee=order.delivery_fee, is_arranged=order.is_arranged,
        ship_to_location=pin, ship_to_address=order.ship_to_address,
        distance_km=float(order.distance_km) if order.distance_km is not None else None,
        weight_kg=float(order.weight_kg) if order.weight_kg is not None else None,
        items_total=order.items_total, total=order.total, expires_at=order.expires_at,
        confirmed_at=order.confirmed_at, completed_at=order.completed_at, closed_at=order.closed_at,
        cancel_reason=order.cancel_reason, buyer_note=order.buyer_note, created_at=order.created_at,
        updated_at=order.updated_at, items=_items_with_photos(db, list(items)), history=list(history),
        contact=dict(name=other_name, phone=other.phone if visible else None, phone_visible=visible,
                     note=None if visible else PHONE_HIDDEN_NOTE),
        actions=order_flow.available_actions(db, viewer, order),
        transport_class=order.transport_class, transport=_transport_out(db, order, visible),
        dispute_until=order_flow.dispute_until(db, order) if order.status == "completed" else None,
        dispute=dispute_brief(db, order),
    )


def _items_with_photos(db: Session, items: list[OrderItem]) -> list[OrderItemOut]:
    """Each line with its listing's or product's cover photo (the primary one, else the first)."""
    listing_ids = [i.listing_id for i in items if i.listing_id is not None]
    product_ids = [i.product_id for i in items if i.product_id is not None]
    covers: dict[tuple[str, int], Image] = {}
    if listing_ids or product_ids:
        stmt = (select(Image).where(or_(Image.listing_id.in_(listing_ids), Image.product_id.in_(product_ids)))
                .order_by(Image.is_primary.desc(), Image.sort_order, Image.id))
        for im in db.scalars(stmt):
            key = ("listing", im.listing_id) if im.listing_id is not None else ("product", im.product_id)
            covers.setdefault(key, im)
    out = []
    for item in items:
        key = ("listing", item.listing_id) if item.listing_id is not None else ("product", item.product_id)
        cover = covers.get(key)
        line = OrderItemOut.model_validate(item)
        line.photo = image_svc.to_out(cover) if cover is not None else None
        out.append(line)
    return out


def _transport_out(db: Session, order: Order, visible: bool) -> dict[str, Any] | None:
    t = order_flow.transport_of(db, order)
    if t is None:
        return None
    shown = visible and t.status in ("arranged", "in_transit", "delivered")
    return dict(status=t.status, final_fee=t.final_fee, transporter_name=t.transporter_name if shown else None,
                transporter_phone=t.transporter_phone if shown else None)


def dispute_brief(db: Session, order: Order) -> dict[str, Any] | None:
    d = db.scalars(select(Dispute).where(Dispute.order_id == order.id).order_by(Dispute.id.desc()).limit(1)).first()
    if d is None:
        return None
    return dict(id=d.id, status=d.status, raised_by="buyer" if d.raised_by == order.buyer_id else "provider",
                reason=d.reason, outcome=d.outcome, resolution_note=d.resolution_note,
                restore_stock=d.restore_stock, created_at=d.created_at, resolved_at=d.resolved_at)


def get_order(db: Session, user: User, order_id: int) -> OrderOut:
    """Only the buyer, the provider or an admin (404 when missing, NOT_A_PARTY otherwise)."""
    order = db.get(Order, order_id)
    if order is None:
        raise AppError("NOT_FOUND", details={"order_id": order_id})
    _, provider_user = provider_of(db, order)
    if not user.is_admin and user.id not in (order.buyer_id, provider_user.id, workshop_user_id(db, order)):
        raise AppError("NOT_A_PARTY")
    return order_out(db, user, order)


def list_orders(db: Session, user: User, role: str, status: list[str], open_only: bool,
                params: PageParams) -> tuple[list[OrderOut], int]:
    """buying: orders you placed. selling: orders to your seller profile. crafting: product
    orders to your craftsman profile. Newest first."""
    stmt = select(Order)
    if role == "buying":
        stmt = stmt.where(Order.buyer_id == user.id)
    elif role == "selling":
        stmt = stmt.join(SellerProfile, SellerProfile.id == Order.seller_id).where(SellerProfile.user_id == user.id)
    else:
        stmt = stmt.join(CraftsmanProfile, CraftsmanProfile.id == Order.craftsman_id).where(
            CraftsmanProfile.user_id == user.id)
    if status:
        stmt = stmt.where(Order.status.in_(status))
    if open_only:
        stmt = stmt.where(Order.status.in_(OPEN_ORDER_STATUS))
    rows, total = paginate(db, stmt.order_by(Order.created_at.desc(), Order.id.desc()), params)
    return [order_out(db, user, r[0]) for r in rows], total
