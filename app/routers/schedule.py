"""Scan schedule preference — when the autonomous market scan should run.

This only stores the preference. The scan itself doesn't exist yet (lands with
Phase 2 sourcing) and won't fire until the app runs continuously (Phase 7).
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import ScanSchedule
from app.schemas import ScheduleData, ScheduleOut

router = APIRouter()


@router.get("/schedule", response_model=ScheduleOut)
def get_schedule(db: Session = Depends(get_db)) -> ScheduleOut:
    row = db.get(ScanSchedule, 1)
    if row is None:
        row = ScanSchedule(id=1)
        db.add(row)
        db.commit()
        db.refresh(row)
    return ScheduleOut(id=row.id, days=row.days, time_of_day=row.time_of_day)


@router.put("/schedule", response_model=ScheduleOut)
def update_schedule(data: ScheduleData, db: Session = Depends(get_db)) -> ScheduleOut:
    row = db.get(ScanSchedule, 1) or ScanSchedule(id=1)
    row.days = sorted(set(d for d in data.days if 0 <= d <= 6))
    row.time_of_day = data.time_of_day
    db.merge(row)
    db.commit()
    return ScheduleOut(id=1, days=row.days, time_of_day=row.time_of_day)
