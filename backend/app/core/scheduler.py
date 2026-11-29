"""Background jobs (tasks 5.7 and 6.5). APScheduler runs the order expiry sweep and the job
sweep every expiry_sweep_minutes inside each API process. Running them in several processes
at once is safe: both claim rows with FOR UPDATE SKIP LOCKED and recheck each one
(order_flow, job_flow). They are off in tests, which call the sweeps directly with a shifted
clock."""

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


def sweep_jobs() -> None:
    from app.db.session import SessionLocal
    from app.services.job_flow import sweep

    db = SessionLocal()
    try:
        result = sweep(db)
        if result.requests or result.reminders or result.quote_reminders:
            log.info("job sweep: requests %s, ready reminders %s, quote reminders %s", result.requests,
                     result.reminders, result.quote_reminders)
    except Exception:  # a failed run is logged and retried on the next tick
        log.exception("job sweep failed")
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler | None:
    settings = get_settings()
    if not settings.scheduler_enabled or settings.app_env == "test":
        return None
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(sweep_expired_orders, "interval", minutes=settings.expiry_sweep_minutes,
                      id="order_expiry_sweep", max_instances=1, coalesce=True, replace_existing=True)
    scheduler.add_job(sweep_jobs, "interval", minutes=settings.expiry_sweep_minutes,
                      id="job_sweep", max_instances=1, coalesce=True, replace_existing=True)
    scheduler.start()
    return scheduler
