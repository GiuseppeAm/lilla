"""Phase 3 — Scoring: manual trigger. Scores every Opportunity that doesn't
already have a Score row (idempotent — safe to call again after a new scan)."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import ScoringResultOut
from app.services.scoring import run_scoring

router = APIRouter()


@router.post("/score/run", response_model=ScoringResultOut)
def trigger_scoring(db: Session = Depends(get_db)) -> ScoringResultOut:
    try:
        result = run_scoring(db)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return ScoringResultOut(
        scored=result.scored,
        skipped_low_relevance=result.skipped_low_relevance,
        skipped_location=result.skipped_location,
        errors=result.errors,
    )
