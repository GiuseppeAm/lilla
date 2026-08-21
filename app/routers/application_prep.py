"""Phase 5 — Applications: generate/regenerate the staged (never auto-submitted) draft
for one opportunity. See app/services/application_prep.py for the design rationale."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Application
from app.schemas import ApplicationOut
from app.services import application_prep as svc

router = APIRouter()


def _to_out(app_row: Application) -> ApplicationOut:
    return ApplicationOut(
        opportunity_id=app_row.opportunity_id,
        tailored_summary=app_row.tailored_summary,
        tailored_experiences=app_row.tailored_experiences or [],
        tailored_skills=app_row.tailored_skills or [],
        cover_letter=app_row.cover_letter,
        gaps_flagged=app_row.gaps_flagged or [],
        status=app_row.status,
        updated_at=app_row.updated_at,
    )


@router.get("/opportunities/{opportunity_id}/application", response_model=ApplicationOut | None)
def get_application(opportunity_id: int, db: Session = Depends(get_db)) -> ApplicationOut | None:
    row = db.query(Application).filter(Application.opportunity_id == opportunity_id).first()
    return _to_out(row) if row else None


@router.post("/opportunities/{opportunity_id}/application", response_model=ApplicationOut)
def create_application(opportunity_id: int, db: Session = Depends(get_db)) -> ApplicationOut:
    try:
        row = svc.generate_application(db, opportunity_id)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return _to_out(row)


class ExperienceIndex(BaseModel):
    index: int


@router.post(
    "/opportunities/{opportunity_id}/application/regenerate/summary",
    response_model=ApplicationOut,
)
def regen_summary(opportunity_id: int, db: Session = Depends(get_db)) -> ApplicationOut:
    try:
        row = svc.regenerate_summary(db, opportunity_id)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return _to_out(row)


@router.post(
    "/opportunities/{opportunity_id}/application/regenerate/experience",
    response_model=ApplicationOut,
)
def regen_experience(
    opportunity_id: int, body: ExperienceIndex, db: Session = Depends(get_db)
) -> ApplicationOut:
    try:
        row = svc.regenerate_experience(db, opportunity_id, body.index)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return _to_out(row)


@router.post(
    "/opportunities/{opportunity_id}/application/regenerate/skills",
    response_model=ApplicationOut,
)
def regen_skills(opportunity_id: int, db: Session = Depends(get_db)) -> ApplicationOut:
    try:
        row = svc.regenerate_skills(db, opportunity_id)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return _to_out(row)


@router.post(
    "/opportunities/{opportunity_id}/application/regenerate/cover-letter",
    response_model=ApplicationOut,
)
def regen_cover_letter(opportunity_id: int, db: Session = Depends(get_db)) -> ApplicationOut:
    try:
        row = svc.regenerate_cover_letter(db, opportunity_id)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return _to_out(row)
