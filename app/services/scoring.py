"""Score opportunities for affinity against the Master CV + Preferences.job_description.

No separate relevance pre-filter here anymore. A Haiku semantic pre-filter was tried and
reverted (2026-07-15): it over-rejected genuinely relevant opportunities on secondary
preference grounds (sector/geography) despite explicit instructions not to, and ignored
its own stated uncertainty — a Haiku reliability ceiling on this specific judgment, not a
prompt-wording problem. See PROJECT.md Phase 3 for the full investigation. Noise reduction
now happens upstream, for free, in services/sourcing.py (Adzuna `what_and` + the universal
query-word-overlap filter) — the full Sonnet scorer below already classifies remaining
noise correctly (proven in the original 26-item live test), just at full cost per item.

Filters (locations, ral_min) are guidance, not hard exclusion (user instruction,
2026-07-06): the model is told to weigh them, never to reflexively tank the score
for a strong-fit role that's merely outside them.

No Taste Profile few-shot yet — Phase 6's job, once ratings exist. The prompt has
room to add it later without restructuring.
"""

from dataclasses import dataclass, field

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import MasterCV, Opportunity, Preferences, Score
from app.services.location_filter import passes_location
from app.services.usage import record_usage

SYSTEM_TEMPLATE = """You assess how well a job opportunity fits a specific candidate, for LillA
(their personal head-hunter agent). You are honest and specific, not encouraging by default —
the candidate relies on your rationale to decide where to spend their attention.

Ground rules:
- Base your assessment ONLY on the candidate profile and opportunity text given below. Never
  assume facts not stated in either.
- `locations` and `ral_min` below are the candidate's PREFERENCES, not hard requirements. A
  role that's a strong match on seniority and domain but slightly outside them should still
  score well — note the mismatch honestly in location_fit/compensation_fit, don't let it
  reflexively tank predicted_fit. Conversely, matching the preferences doesn't rescue a role
  that's a poor fit on substance.
- Be concrete in `concerns`: real, specific gaps or risks (e.g. "no mention of P&L ownership"),
  not vague hedging. If there are none, say so plainly rather than inventing one.
- `predicted_fit` is 1 (poor fit) to 5 (excellent fit).

CANDIDATE PROFILE
{profile}

WHAT THE CANDIDATE IS LOOKING FOR (their own words)
{job_description}

CANDIDATE PREFERENCES (guidance, not hard filters)
Locations: {locations}
Minimum gross salary: {ral_min}
"""


class ScoreOutput(BaseModel):
    predicted_fit: int = Field(ge=1, le=5)
    rationale: str
    seniority_fit: str
    domain_fit: str
    location_fit: str
    compensation_fit: str
    highlights: list[str]
    concerns: list[str]


@dataclass
class ScoringResult:
    scored: int = 0
    skipped_low_relevance: int = 0
    skipped_location: int = 0
    errors: list[str] = field(default_factory=list)


def _format_profile(cv: MasterCV) -> str:
    parts = []
    if cv.summary:
        parts.append(f"Summary: {cv.summary}")
    for exp in cv.experiences:
        span = f"{exp.get('start_date') or '?'} - {exp.get('end_date') or 'present'}"
        parts.append(f"- {exp.get('role')} at {exp.get('company')} ({span})")
        for hl in (exp.get("highlights") or [])[:4]:
            parts.append(f"    - {hl}")
    if cv.skills:
        parts.append(f"Skills: {', '.join(cv.skills)}")
    return "\n".join(parts) or "(no CV on file)"


def _build_system_prompt(cv: MasterCV, prefs: Preferences) -> str:
    return SYSTEM_TEMPLATE.format(
        profile=_format_profile(cv),
        job_description=prefs.job_description or "(not specified)",
        locations=", ".join(prefs.locations) if prefs.locations else "(not specified)",
        ral_min=f"{prefs.ral_min:,}" if prefs.ral_min else "(not specified)",
    )


def _score_one(opp: Opportunity, system_prompt: str, db: Session) -> ScoreOutput:
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    user_content = (
        f"OPPORTUNITY\n"
        f"Title: {opp.title}\n"
        f"Company: {opp.company or '(unknown)'}\n"
        f"Location: {opp.location or '(unspecified)'}\n"
        f"Salary: {opp.salary or '(not listed)'}\n"
        f"Description:\n{opp.description or '(no description provided)'}"
    )
    response = client.messages.parse(
        model=settings.scoring_model,
        max_tokens=3000,
        # Cached: identical for every opportunity in this run (same CV + preferences).
        system=[{"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": user_content}],
        output_format=ScoreOutput,
    )
    record_usage(
        db,
        service="anthropic",
        operation="opportunity_scoring",
        model=settings.scoring_model,
        usage=response.usage,
        request_id=response._request_id,
        ref=f"opportunity:{opp.id}",
    )
    return response.parsed_output


def run_scoring(db: Session) -> ScoringResult:
    cv = db.get(MasterCV, 1)
    prefs = db.get(Preferences, 1)
    if cv is None or prefs is None:
        raise ValueError("Upload a CV and set Preferences before scoring.")

    already_scored = select(Score.opportunity_id)
    unscored = db.execute(
        select(Opportunity).where(Opportunity.id.not_in(already_scored))
    ).scalars().all()

    result = ScoringResult()
    system_prompt = _build_system_prompt(cv, prefs)

    for opp in unscored:
        # Relevance is recomputed whenever the search profile changes, so an opportunity found
        # under an older profile can fall below the bar before it's ever scored. Checking here
        # (not only at ingest) stops us paying Sonnet for those. A null relevance predates the
        # semantic gate entirely and is let through rather than silently dropped.
        if opp.relevance is not None and opp.relevance < settings.relevance_threshold:
            result.skipped_low_relevance += 1
            continue

        # Same reasoning as the relevance check above: a location preference set (or changed)
        # after this row was ingested shouldn't cost a Sonnet call on a row that would now be
        # filtered at sourcing time.
        if not passes_location(opp.location, prefs.locations, prefs.remote_ok):
            result.skipped_location += 1
            continue

        try:
            output = _score_one(opp, system_prompt, db)
        except Exception as e:
            result.errors.append(f"opportunity {opp.id} ({opp.title!r}): {e}")
            continue

        db.add(
            Score(
                opportunity_id=opp.id,
                predicted_fit=output.predicted_fit,
                rationale=output.rationale,
                feature_breakdown={
                    "seniority_fit": output.seniority_fit,
                    "domain_fit": output.domain_fit,
                    "location_fit": output.location_fit,
                    "compensation_fit": output.compensation_fit,
                    "highlights": output.highlights,
                    "concerns": output.concerns,
                },
            )
        )
        # Commit per opportunity: each LLM call already cost money, so its result
        # must survive even if the run is interrupted (killed, crashed) before the
        # whole batch finishes — a scan over dozens of items can run for a while.
        db.commit()
        result.scored += 1

    return result
