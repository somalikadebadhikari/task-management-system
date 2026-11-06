"""Background job: checks for escalations on a timer, independent of any user request."""
import logging
import os

from apscheduler.schedulers.background import BackgroundScheduler

from app.database import SessionLocal
from app.services.escalation_service import run_escalation_check

log = logging.getLogger("uvicorn.error")      # shows up in the same console as uvicorn's own logs
_scheduler = None


def _job():
    db = SessionLocal()
    try:
        made = run_escalation_check(db)
        if made:
            log.info("Scheduler: created %d escalation(s)", len(made))
    except Exception:                         # a failed run must never kill the scheduler
        log.exception("Scheduler: escalation check failed")
        db.rollback()
    finally:
        db.close()


def start_scheduler():
    global _scheduler
    if os.getenv("SCHEDULER_ENABLED", "true").lower() != "true":
        return
    seconds = float(os.getenv("SCHEDULER_INTERVAL_SECONDS", "60"))
    _scheduler = BackgroundScheduler()
    _scheduler.add_job(_job, "interval", seconds=seconds, max_instances=1, coalesce=True)
    _scheduler.start()
    log.info("Scheduler started: escalation check every %s s", seconds)


def stop_scheduler():
    global _scheduler
    if _scheduler:
        _scheduler.shutdown(wait=False)
        _scheduler = None
