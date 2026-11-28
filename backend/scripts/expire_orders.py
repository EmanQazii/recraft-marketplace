"""Run the order expiry sweep once (task 5.7), e.g. from cron when the in-process scheduler
is turned off with SCHEDULER_ENABLED=false.

Run from backend/:  python -m scripts.expire_orders
"""

from app.db.session import SessionLocal
from app.services.order_flow import expire_due


def main() -> None:
    db = SessionLocal()
    try:
        ids = expire_due(db)
    finally:
        db.close()
    print(f"Expired {len(ids)} orders" + (f": {ids}" if ids else ""))


if __name__ == "__main__":
    main()
