"""Background jobs (task 5.7). APScheduler runs the order expiry sweep every
expiry_sweep_minutes inside each API process. Running it in several processes at once is
safe: the sweep claims rows with FOR UPDATE SKIP LOCKED and rechecks each one (order_flow).
It is off in tests, which call the sweep directly with a shifted clock."""

import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import get_settings

log = logging.getLogger(__name__)


def sweep_expired_orders() -> None:
    from app.db.session import SessionLocal
    from app.services.order_flow import expire_due

    db = SessionLocal()
    try:
        ids = expire_due(db)
        if ids:
            log.info("expired %d orders: %s", len(ids), ids)
    except Exception:  # a failed run is logged and retried on the next tick
        log.exception("order expiry sweep failed")
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler | None:
    settings = get_settings()
    if not settings.scheduler_enabled or settings.app_env == "test":
        return None
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(sweep_expired_orders, "interval", minutes=settings.expiry_sweep_minutes,
                      id="order_expiry_sweep", max_instances=1, coalesce=True, replace_existing=True)
    scheduler.start()
    return scheduler
