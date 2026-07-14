"""Phase 2 — Sourcing: manual scan trigger + opportunity listing.

Autonomous scheduling (reading ScanSchedule) lands with Phase 7's always-on
runtime; for now a scan is triggered manually via this endpoint.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Opportunity
from app.schemas import OpportunityOut, ScanResultOut
from app.services.sourcing import run_scan

router = APIRouter()


@router.post("/scan/run", response_model=ScanResultOut)
def trigger_scan(db: Session = Depends(get_db)) -> ScanResultOut:
    try:
        result = run_scan(db)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return ScanResultOut(
        queries_run=result.queries_run,
        fetched_by_source=result.fetched_by_source,
        new_opportunities=result.new_opportunities,
        duplicates_skipped=result.duplicates_skipped,
        errors=result.errors,
    )


@router.get("/opportunities", response_model=list[OpportunityOut])
def list_opportunities(db: Session = Depends(get_db)) -> list[OpportunityOut]:
    rows = db.execute(
        select(Opportunity).order_by(Opportunity.fetched_at.desc()).limit(100)
    ).scalars().all()
    return [OpportunityOut.model_validate(r, from_attributes=True) for r in rows]
