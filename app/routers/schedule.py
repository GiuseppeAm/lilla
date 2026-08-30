"""Scan schedule preference — when the autonomous market scan runs.

Storage + CRUD only; the actual trigger lives in app/services/scheduler.py,
which reads this row every minute and fires scan -> score -> notify when the
configured day/time matches.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import ScanSchedule
from app.schemas import ScheduleData, ScheduleOut

router = APIRouter()


def _out(row: ScanSchedule) -> ScheduleOut:
    return ScheduleOut(
        id=row.id,
        days=row.days,
        time_of_day=row.time_of_day,
        last_run_at=row.last_run_at,
        last_run_summary=row.last_run_summary,
    )


@router.get("/schedule", response_model=ScheduleOut)
def get_schedule(db: Session = Depends(get_db)) -> ScheduleOut:
    row = db.get(ScanSchedule, 1)
    if row is None:
        row = ScanSchedule(id=1)
        db.add(row)
        db.commit()
        db.refresh(row)
    return _out(row)


@router.put("/schedule", response_model=ScheduleOut)
def update_schedule(data: ScheduleData, db: Session = Depends(get_db)) -> ScheduleOut:
    row = db.get(ScanSchedule, 1) or ScanSchedule(id=1)
    row.days = sorted(set(d for d in data.days if 0 <= d <= 6))
    row.time_of_day = data.time_of_day
    db.merge(row)
    db.commit()
    return _out(row)
