"""The search profile: what LillA looks for, and the queries it derives from that.

Exposed so the user can see and correct it. Before this existed, the profile was
regenerated (differently) on every scan and there was no way to fix a bad query — only
re-roll it and hope.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import MasterCV, Preferences, SearchProfile
from app.schemas import SearchProfileData, SearchProfileOut
from app.services import search_profile as svc
from app.services.query_composition import compose_queries

router = APIRouter()


def _to_out(db: Session, profile: SearchProfile) -> SearchProfileOut:
    cv, prefs = db.get(MasterCV, 1), db.get(Preferences, 1)
    stale = bool(cv and prefs and svc.is_stale(profile, cv, prefs))
    query_count = len(compose_queries(profile, prefs)) if prefs else 0
    return SearchProfileOut(
        target_titles=profile.target_titles,
        function_terms=profile.function_terms,
        sector_terms=profile.sector_terms,
        exclusion_terms=profile.exclusion_terms,
        generated_at=profile.generated_at,
        user_edited=profile.user_edited,
        stale=stale,
        query_count=query_count,
        long_titles=svc.long_titles(profile.target_titles),
    )


@router.get("/search-profile", response_model=SearchProfileOut | None)
def read_search_profile(db: Session = Depends(get_db)) -> SearchProfileOut | None:
    """The current profile, or null if none has been generated yet."""
    profile = db.get(SearchProfile, 1)
    return _to_out(db, profile) if profile else None


@router.put("/search-profile", response_model=SearchProfileOut)
def save_search_profile(
    data: SearchProfileData, db: Session = Depends(get_db)
) -> SearchProfileOut:
    try:
        profile = svc.update_profile(
            db,
            target_titles=data.target_titles,
            function_terms=data.function_terms,
            sector_terms=data.sector_terms,
            exclusion_terms=data.exclusion_terms,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
    return _to_out(db, profile)


@router.post("/search-profile/rebuild", response_model=SearchProfileOut)
def rebuild(db: Session = Depends(get_db)) -> SearchProfileOut:
    """Regenerate from the current CV + Preferences, discarding any hand edits."""
    try:
        result = svc.rebuild_search_profile(db)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return _to_out(db, result.profile)
