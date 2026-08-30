"""Phase 8 — automatic scan/score/notify, fired on the user's ScanSchedule.

Runs the same pipeline as the manual "Cerca e valuta" button (run_scan ->
run_scoring -> send_digest), triggered instead by an in-process APScheduler
job that checks every minute whether "now" matches the configured day/time.
"""

import logging
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import ScanSchedule
from app.services.notify import send_digest
from app.services.scoring import run_scoring
from app.services.sourcing import run_scan

logger = logging.getLogger("lilla.scheduler")

# IT/FR share this UTC offset, so one timezone covers both (see ScanSchedule docstring).
TIMEZONE = ZoneInfo("Europe/Rome")


def _as_local(dt: datetime | None) -> datetime | None:
    """SQLite drops tzinfo, so values read back are naive while freshly-set ones are aware."""
    if dt is None:
        return None
    aware = dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return aware.astimezone(TIMEZONE)


def check_and_run() -> None:
    """Called every minute. Fires the pipeline at most once per Rome calendar day, only
    when today's weekday and the current HH:MM match the configured schedule."""
    db = SessionLocal()
    try:
        schedule = db.get(ScanSchedule, 1)
        if schedule is None or not schedule.days:
            return

        now = datetime.now(TIMEZONE)
        last_run = _as_local(schedule.last_run_at)
        if last_run is not None and last_run.date() == now.date():
            return
        if now.weekday() not in schedule.days:
            return
        if now.strftime("%H:%M") != schedule.time_of_day:
            return

        _run_pipeline(db, schedule, now)
    finally:
        db.close()


def _run_pipeline(db: Session, schedule: ScanSchedule, now: datetime) -> None:
    summary: dict = {
        "new_opportunities": 0,
        "scored": 0,
        "notified": 0,
        "errors": [],
    }

    try:
        scan_result = run_scan(db)
        summary["new_opportunities"] = scan_result.new_opportunities
        summary["errors"].extend(scan_result.errors)
    except Exception as e:
        summary["errors"].append(f"scan: {e}")

    try:
        score_result = run_scoring(db)
        summary["scored"] = score_result.scored
        summary["errors"].extend(score_result.errors)
    except Exception as e:
        summary["errors"].append(f"scoring: {e}")

    try:
        notify_result = send_digest(db)
        summary["notified"] = notify_result.count
        summary["errors"].extend(notify_result.errors)
    except Exception as e:
        summary["errors"].append(f"notify: {e}")

    schedule.last_run_at = now
    schedule.last_run_summary = summary
    db.commit()
    logger.info("Scheduled run complete: %s", summary)


_scheduler: BackgroundScheduler | None = None


def start_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        return
    _scheduler = BackgroundScheduler(timezone=TIMEZONE)
    _scheduler.add_job(check_and_run, "interval", minutes=1, id="scan_schedule_check")
    _scheduler.start()


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
