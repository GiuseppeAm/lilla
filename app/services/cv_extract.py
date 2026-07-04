"""Parse a CV PDF into a structured Master CV.

PyMuPDF extracts raw text; Claude structures it into MasterCVData. The system
prompt enforces guardrail #3 (CV integrity): only facts present in the source,
never inferred or fabricated.
"""

import fitz  # PyMuPDF

from app.config import settings
from app.schemas import MasterCVData

INTEGRITY_SYSTEM = """You extract a person's CV into a structured profile.

Absolute rule: use ONLY information explicitly present in the provided CV text.
- Never invent, infer, or embellish roles, dates, employers, metrics, skills,
  certifications, or language levels.
- If a field is not stated in the text, leave it null or empty. Do not guess.
- Copy facts faithfully. You may normalise formatting (e.g. date style) but not
  the substance.
- Skills: list only skills the CV actually names. Do not add "implied" skills.

Return the structured profile. Preserve the person's own wording in highlights
and summary where practical."""


def extract_text(pdf_path: str) -> str:
    """Extract plain text from every page of the PDF."""
    with fitz.open(pdf_path) as doc:
        return "\n".join(page.get_text() for page in doc)


def structure_cv(raw_text: str) -> MasterCVData:
    """Structure raw CV text into MasterCVData via Claude (validated output).

    Raises if no API key / API error — callers decide how to degrade.
    """
    import anthropic  # imported lazily so upload works even without the SDK path

    # Pass the .env-loaded key explicitly; if None, the SDK falls back to env/other creds.
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.parse(
        model=settings.extraction_model,
        max_tokens=8000,
        system=INTEGRITY_SYSTEM,
        messages=[{"role": "user", "content": f"CV text:\n\n{raw_text}"}],
        output_format=MasterCVData,
    )
    return response.parsed_output
