"""Phase 4 — Notifications: manual trigger, called by the frontend right after scoring."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import NotifyResultOut
from app.services.notify import send_digest

router = APIRouter()


@router.post("/notify/run", response_model=NotifyResultOut)
def trigger_notify(db: Session = Depends(get_db)) -> NotifyResultOut:
    result = send_digest(db)
    return NotifyResultOut(sent=result.sent, count=result.count, errors=result.errors)
