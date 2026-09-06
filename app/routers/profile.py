"""Phase 1 — Profile: CV upload/extraction/edit + Preferences.

Both Master CV and Preferences are single-row (id=1) at personal scale.
"""

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import MasterCV, Preferences
from app.schemas import MasterCVData, MasterCVOut, PreferencesData, PreferencesOut
from app.services.ats_resolver import resolve_target_companies
from app.services.cv_extract import extract_text, structure_cv
from app.services.location_geocoding import resolve_countries
from app.services.search_profile import sync_after_profile_change

router = APIRouter()

_CV_FIELDS = ("summary", "skills", "achievements")  # simple scalar/list passthrough


def _row_to_master_out(
    row: MasterCV,
    extraction_skipped: bool = False,
    search_profile_rebuilt: bool = False,
    search_profile_edits_replaced: bool = False,
) -> MasterCVOut:
    return MasterCVOut(
        id=row.id,
        contact=row.contact or {},
        summary=row.summary,
        experiences=row.experiences or [],
        skills=row.skills or [],
        education=row.education or [],
        achievements=row.achievements or [],
        languages=row.languages or [],
        source_pdf_path=row.source_pdf_path,
        extraction_skipped=extraction_skipped,
        search_profile_rebuilt=search_profile_rebuilt,
        search_profile_edits_replaced=search_profile_edits_replaced,
    )


def _apply_cv_data(row: MasterCV, data: MasterCVData) -> None:
    row.contact = data.contact.model_dump()
    row.summary = data.summary
    row.experiences = [e.model_dump() for e in data.experiences]
    row.skills = data.skills
    row.education = [e.model_dump() for e in data.education]
    row.achievements = data.achievements
    row.languages = [l.model_dump() for l in data.languages]


@router.post("/cv/upload", response_model=MasterCVOut)
async def upload_cv(file: UploadFile, db: Session = Depends(get_db)) -> MasterCVOut:
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Upload a PDF file.")

    cv_dir = Path(settings.cv_dir)
    cv_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = cv_dir / "master.pdf"
    pdf_path.write_bytes(await file.read())

    raw_text = extract_text(str(pdf_path))

    extraction_skipped = False
    try:
        data = structure_cv(raw_text, db)
    except Exception:
        # No API key or LLM error: keep raw text so the user can add the key and
        # re-run, or fill the profile manually. Never block the upload.
        data = MasterCVData()
        extraction_skipped = True

    row = db.get(MasterCV, 1) or MasterCV(id=1)
    _apply_cv_data(row, data)
    row.raw_text = raw_text
    row.source_pdf_path = str(pdf_path)
    db.merge(row)
    db.commit()

    rebuilt, replaced = sync_after_profile_change(db)
    return _row_to_master_out(db.get(MasterCV, 1), extraction_skipped, rebuilt, replaced)


@router.get("/cv", response_model=MasterCVOut)
def get_cv(db: Session = Depends(get_db)) -> MasterCVOut:
    row = db.get(MasterCV, 1)
    if row is None:
        raise HTTPException(404, "No Master CV yet — upload one first.")
    return _row_to_master_out(row)


@router.put("/cv", response_model=MasterCVOut)
def update_cv(data: MasterCVData, db: Session = Depends(get_db)) -> MasterCVOut:
    row = db.get(MasterCV, 1) or MasterCV(id=1)
    _apply_cv_data(row, data)
    db.merge(row)
    db.commit()

    rebuilt, replaced = sync_after_profile_change(db)
    return _row_to_master_out(db.get(MasterCV, 1), False, rebuilt, replaced)


@router.get("/preferences", response_model=PreferencesOut)
def get_preferences(db: Session = Depends(get_db)) -> PreferencesOut:
    row = db.get(Preferences, 1)
    if row is None:
        return PreferencesOut(id=1)  # empty defaults until set
    return PreferencesOut(
        id=row.id,
        location_countries=row.location_countries or [],
        **PreferencesData.model_validate(row, from_attributes=True).model_dump(),
    )


@router.put("/preferences", response_model=PreferencesOut)
def update_preferences(data: PreferencesData, db: Session = Depends(get_db)) -> PreferencesOut:
    location_countries, unresolved = resolve_countries(data.locations)
    if unresolved:
        raise HTTPException(
            400,
            f"Location not recognized: {', '.join(unresolved)}. Check the spelling and try again.",
        )

    row = db.get(Preferences, 1) or Preferences(id=1)
    resolve_target_companies(data.target_companies, row.target_companies or [])
    for k, v in data.model_dump().items():
        setattr(row, k, v)
    row.location_countries = location_countries
    db.merge(row)
    db.commit()

    rebuilt, replaced = sync_after_profile_change(db)
    return PreferencesOut(
        id=1,
        **data.model_dump(),
        location_countries=location_countries,
        search_profile_rebuilt=rebuilt,
        search_profile_edits_replaced=replaced,
    )
