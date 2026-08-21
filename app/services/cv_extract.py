"""Parse a CV PDF into a structured Master CV.

PyMuPDF extracts raw text; Claude structures it into MasterCVData. The system
prompt enforces guardrail #3 (CV integrity): only facts present in the source,
never inferred or fabricated.
"""

import fitz  # PyMuPDF
from sqlalchemy.orm import Session

from app.config import settings
from app.schemas import MasterCVData
from app.services.usage import record_usage

INTEGRITY_SYSTEM = """You extract a person's CV into a structured profile.

Absolute rule: use ONLY information explicitly present in the provided CV text.
- Never invent, infer, or embellish roles, dates, employers, metrics, skills,
  certifications, or language levels.
- If a field is not stated in the text, leave it null or empty. Do not guess.
- Copy facts faithfully. You may normalise formatting (e.g. date style) but not
  the substance.

Completeness (extract everything, drop nothing):
- Capture EVERY work experience the CV lists, in the same order (usually most
  recent first). Do not merge two roles into one, and do not skip the first or
  last entry. Each role's bullet points become its highlights, one per entry.
- Each experience has separate `company` and `location` fields. When the CV states
  them together on one line (e.g. "Acme Corp, Paris, France"), split them: `company`
  gets only the employer name, `location` gets only the place. Never leave the
  location text duplicated inside `company`.
- Capture ALL skills wherever they appear, whether in a dedicated skills section
  or mentioned within experience descriptions. List each as a separate entry;
  do not lump several skills into one string.
- Preserve the person's own wording in highlights and summary where practical.

Return the structured profile."""


def extract_text(pdf_path: str) -> str:
    """Extract plain text from every page of the PDF.

    sort=True orders text blocks by position (top-to-bottom, left-to-right) so
    reading order matches the visual layout. Without it, some CV layouts emit
    sections out of order (e.g. the most recent role detached from its bullets).
    """
    with fitz.open(pdf_path) as doc:
        return "\n".join(page.get_text("text", sort=True) for page in doc)


def structure_cv(raw_text: str, db: Session | None = None) -> MasterCVData:
    """Structure raw CV text into MasterCVData via Claude (validated output).

    Raises if no API key / API error — callers decide how to degrade. When `db`
    is given, records the call's cost in the usage-tracking table.
    """
    import anthropic  # imported lazily so upload works even without the SDK path

    # Pass the .env-loaded key explicitly; if None, the SDK falls back to env/other creds.
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.parse(
        model=settings.extraction_model,
        max_tokens=16000,
        system=INTEGRITY_SYSTEM,
        messages=[{"role": "user", "content": f"CV text:\n\n{raw_text}"}],
        output_format=MasterCVData,
    )
    if db is not None:
        record_usage(
            db,
            service="anthropic",
            operation="cv_extraction",
            model=settings.extraction_model,
            usage=response.usage,
            request_id=response._request_id,
            ref="master_cv:1",
        )
    return response.parsed_output
