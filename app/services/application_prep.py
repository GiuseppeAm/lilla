"""Phase 5 — Applications: generate tailored CV sections + a cover letter for one opportunity.

Text, not a rendered file (see Application model docstring for why): the user copies each
section into their own CV document by hand. LillA's job is narrower and safer as a result —
generate on-target content, not reproduce someone else's page layout.

Guardrail #3 (CV integrity) applies exactly as it does to extraction: reorder, re-emphasise,
rephrase — never invent a role, date, employer, metric, skill, or certification not already
in the Master CV. Enforced in the prompt, the same way cv_extract.py's INTEGRITY_SYSTEM does.

Character budgets keep the result pasteable into a one-page CV: each section's target length
is measured off the *actual* Master CV section, not a fixed guess, so it adapts to however
long the user's real CV sections are.
"""

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Application, MasterCV, Opportunity, Preferences, Score

INTEGRITY_RULE = """Absolute rule, same as when this CV was first extracted: use ONLY
information already present in the Master CV below. Never invent, infer, or embellish a role,
employer, date, metric, skill, or certification. You may reorder, re-emphasise, and rephrase —
choosing which true facts to foreground and how to phrase them — but the substance must stay
exactly what the candidate actually did."""

GENERATE_SYSTEM = f"""You tailor a candidate's CV summary, experience highlights, and skill
list to a specific job opportunity, and draft a cover letter — for LillA, a personal
head-hunter agent whose output the candidate reviews and copies by hand into their own CV
document (never submitted automatically).

{INTEGRITY_RULE}

Each section has a target length in characters, given below — matched to how long that
section already is in the candidate's real CV, so the result still fits the one-page layout
they already have. Treat it as a firm budget (aim within ~15%), not a floor to pad past.

For the summary and each experience's highlights: keep the same underlying facts and
achievements as the original, but choose the phrasing and emphasis that speaks most directly
to what this specific opportunity is asking for.

Return exactly one entry in `experiences` per experience listed above, in the same [index]
order, covering every one — never omit, merge, or reorder an experience.

For skills: select and order from the candidate's ACTUAL skills list only — the same count as
given, just reordered/selected for relevance. Never add a skill that isn't already listed.

For the cover letter: reference only real facts from the CV. Address the specific role and
company. Concise, no generic filler ("I am writing to express my interest..."), no invented
enthusiasm — specific and grounded, the way the candidate's own CV highlights are."""


class TailoredExperience(BaseModel):
    highlights: list[str]


class ApplicationDraft(BaseModel):
    summary: str
    experiences: list[TailoredExperience]
    skills: list[str]
    cover_letter: str


class SectionOutput(BaseModel):
    """Structured output for a single-section regenerate call."""

    content: str = Field(description="The regenerated text, or for skills a comma-separated list")


def _opp_context(opp: Opportunity) -> str:
    return (
        f"OPPORTUNITY\nTitle: {opp.title}\nCompany: {opp.company or '(unknown)'}\n"
        f"Description:\n{opp.description or '(no description provided)'}"
    )


def _cv_context(cv: MasterCV) -> str:
    exp_lines = []
    for i, exp in enumerate(cv.experiences or []):
        highlights = exp.get("highlights") or []
        budget = sum(len(h) for h in highlights)
        exp_lines.append(
            f"[{i}] {exp.get('role')} at {exp.get('company')} "
            f"({exp.get('start_date') or '?'} - {exp.get('end_date') or 'present'})\n"
            f"    original highlights (target ~{budget} chars total):\n"
            + "\n".join(f"      - {h}" for h in highlights)
        )
    summary_budget = len(cv.summary or "")
    return (
        f"MASTER CV\n"
        f"Summary (target ~{summary_budget} chars):\n{cv.summary or '(none)'}\n\n"
        f"Experiences:\n" + "\n".join(exp_lines) + "\n\n"
        f"Skills ({len(cv.skills or [])} total, select/reorder only from these): "
        f"{', '.join(cv.skills or [])}"
    )


def _prefs_context(prefs: Preferences) -> str:
    return f"WHAT THE CANDIDATE IS LOOKING FOR: {prefs.job_description or '(not specified)'}"


def _gaps_from_score(score: Score | None) -> list[str]:
    """Reuse the scorer's own concerns rather than re-deriving gaps with another LLM call —
    it already analysed this exact opportunity against this exact CV."""
    if not score or not score.feature_breakdown:
        return []
    return score.feature_breakdown.get("concerns", [])


def _enforce_real_skills(skills: list[str], real_skills: list[str]) -> list[str]:
    """Guardrail #3 in code, not just in the prompt (same pattern as the ≤3-word title rule in
    search_profile.py): drop anything the model returned that isn't a literal (case-insensitive)
    match against the candidate's actual skill list, rather than trusting the prompt alone."""
    allowed = {s.lower(): s for s in real_skills}
    return [allowed[s.lower()] for s in skills if s.lower() in allowed]


def _enforce_experience_alignment(experiences: list, cv: MasterCV) -> None:
    """One tailored entry per real experience, same order — a model that drops, merges, or
    reorders an experience would otherwise silently attribute the wrong role's highlights to
    `cv.experiences[i]` (regenerate_experience(index=i) reads/writes by position). Fail loudly
    rather than store misaligned data."""
    expected = len(cv.experiences or [])
    if len(experiences) != expected:
        raise ValueError(
            f"Model returned {len(experiences)} experience(s), expected {expected} "
            f"(one per Master CV experience, same order) — not saving a misaligned draft."
        )


def generate_application(db: Session, opportunity_id: int) -> Application:
    import anthropic

    opp = db.get(Opportunity, opportunity_id)
    cv = db.get(MasterCV, 1)
    prefs = db.get(Preferences, 1)
    if opp is None:
        raise ValueError("Opportunity not found.")
    if cv is None or prefs is None:
        raise ValueError("Upload a CV and set Preferences first.")
    score = db.query(Score).filter(Score.opportunity_id == opportunity_id).first()

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    user_content = f"{_cv_context(cv)}\n\n{_prefs_context(prefs)}\n\n{_opp_context(opp)}"
    response = client.messages.parse(
        model=settings.scoring_model,
        # Generous: this is summary + every experience's highlights + skills + cover letter
        # in one structured response — a truncated JSON blob fails validation outright
        # (found live: 4000 cut a real 4-experience CV mid-string). Cheap insurance; actual
        # usage is billed on tokens produced, not this ceiling.
        max_tokens=8000,
        system=GENERATE_SYSTEM,
        messages=[{"role": "user", "content": user_content}],
        output_format=ApplicationDraft,
    )
    from app.services.usage import record_usage

    record_usage(
        db,
        service="anthropic",
        operation="application_draft",
        model=settings.scoring_model,
        usage=response.usage,
        request_id=response._request_id,
        ref=f"opportunity:{opportunity_id}",
    )
    draft = response.parsed_output
    _enforce_experience_alignment(draft.experiences, cv)
    tailored_skills = _enforce_real_skills(draft.skills, cv.skills or [])

    app_row = db.query(Application).filter(Application.opportunity_id == opportunity_id).first()
    if app_row is None:
        app_row = Application(opportunity_id=opportunity_id)
        db.add(app_row)

    app_row.tailored_summary = draft.summary
    app_row.tailored_experiences = [{"highlights": e.highlights} for e in draft.experiences]
    app_row.tailored_skills = tailored_skills
    app_row.cover_letter = draft.cover_letter
    app_row.gaps_flagged = _gaps_from_score(score)
    app_row.status = "draft"
    db.commit()
    return app_row


def _regenerate_section(
    db: Session, opportunity_id: int, instruction: str, budget_note: str
) -> str:
    import anthropic

    opp = db.get(Opportunity, opportunity_id)
    cv = db.get(MasterCV, 1)
    prefs = db.get(Preferences, 1)
    if opp is None or cv is None or prefs is None:
        raise ValueError("Missing opportunity, CV, or preferences.")

    system = f"{INTEGRITY_RULE}\n\n{instruction}\n\n{budget_note}"
    user_content = f"{_cv_context(cv)}\n\n{_prefs_context(prefs)}\n\n{_opp_context(opp)}"

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.parse(
        model=settings.scoring_model,
        max_tokens=1500,
        system=system,
        messages=[{"role": "user", "content": user_content}],
        output_format=SectionOutput,
    )
    from app.services.usage import record_usage

    record_usage(
        db,
        service="anthropic",
        operation="application_section_regen",
        model=settings.scoring_model,
        usage=response.usage,
        request_id=response._request_id,
        ref=f"opportunity:{opportunity_id}",
    )
    return response.parsed_output.content


def _get_application(db: Session, opportunity_id: int) -> Application:
    app_row = db.query(Application).filter(Application.opportunity_id == opportunity_id).first()
    if app_row is None:
        raise ValueError("No draft exists yet for this opportunity — generate one first.")
    return app_row


def regenerate_summary(db: Session, opportunity_id: int) -> Application:
    app_row = _get_application(db, opportunity_id)
    cv = db.get(MasterCV, 1)
    budget = len(cv.summary or "")
    content = _regenerate_section(
        db,
        opportunity_id,
        "Rewrite ONLY the candidate's CV summary, tailored to this opportunity.",
        f"Target length: ~{budget} characters (the length of their current summary).",
    )
    app_row.tailored_summary = content
    db.commit()
    return app_row


def regenerate_experience(db: Session, opportunity_id: int, index: int) -> Application:
    app_row = _get_application(db, opportunity_id)
    cv = db.get(MasterCV, 1)
    experiences = cv.experiences or []
    if index < 0 or index >= len(experiences):
        raise ValueError(f"No experience at index {index}.")
    exp = experiences[index]
    highlights = exp.get("highlights") or []
    budget = sum(len(h) for h in highlights)

    content = _regenerate_section(
        db,
        opportunity_id,
        f"Rewrite ONLY the highlights for experience [{index}] "
        f"({exp.get('role')} at {exp.get('company')}), tailored to this opportunity. "
        f"Return them as a single string with one highlight per line.",
        f"Target length: ~{budget} characters total (their current highlights for this role).",
    )
    highlights_out = [line.strip("- ").strip() for line in content.splitlines() if line.strip()]

    tailored = list(app_row.tailored_experiences or [])
    while len(tailored) <= index:
        tailored.append({"highlights": []})
    tailored[index] = {"highlights": highlights_out}
    app_row.tailored_experiences = tailored
    db.commit()
    return app_row


def regenerate_skills(db: Session, opportunity_id: int) -> Application:
    app_row = _get_application(db, opportunity_id)
    cv = db.get(MasterCV, 1)
    content = _regenerate_section(
        db,
        opportunity_id,
        "Re-select and reorder ONLY the candidate's skill list for this opportunity, from "
        "their actual skills given below — same count, never add one that isn't listed. "
        "Return as a comma-separated list.",
        f"Must contain exactly {len(cv.skills or [])} skills, all from the candidate's list.",
    )
    proposed = [s.strip() for s in content.split(",") if s.strip()]
    app_row.tailored_skills = _enforce_real_skills(proposed, cv.skills or [])
    db.commit()
    return app_row


def regenerate_cover_letter(db: Session, opportunity_id: int) -> Application:
    app_row = _get_application(db, opportunity_id)
    content = _regenerate_section(
        db,
        opportunity_id,
        "Rewrite ONLY the cover letter for this opportunity. Concise, specific, grounded in "
        "real facts from the CV, no generic filler.",
        "Target length: roughly 150-250 words.",
    )
    app_row.cover_letter = content
    db.commit()
    return app_row
