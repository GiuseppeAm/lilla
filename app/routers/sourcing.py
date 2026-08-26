"""Phase 2 — Sourcing: manual scan trigger + opportunity listing.

Autonomous scheduling (reading ScanSchedule) lands with Phase 7's always-on
runtime; for now a scan is triggered manually via this endpoint.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Opportunity, Score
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
        low_relevance_skipped=result.low_relevance_skipped,
        location_filtered_skipped=result.location_filtered_skipped,
        ats_companies_checked=result.ats_companies_checked,
        errors=result.errors,
    )


@router.get("/opportunities", response_model=list[OpportunityOut])
def list_opportunities(db: Session = Depends(get_db)) -> list[OpportunityOut]:
    rows = db.execute(
        select(Opportunity, Score)
        .outerjoin(Score, Score.opportunity_id == Opportunity.id)
        # NULL (unscored) sorts last after a DESC fit ordering on SQLite.
        .order_by(Score.predicted_fit.desc(), Opportunity.fetched_at.desc())
        .limit(200)
    ).all()
    out = []
    for opp, score in rows:
        item = OpportunityOut.model_validate(opp, from_attributes=True)
        if score is not None:
            item.predicted_fit = score.predicted_fit
            item.rationale = score.rationale
            item.feature_breakdown = score.feature_breakdown
            item.scored_at = score.created_at
        out.append(item)
    return out
