"""Build the SearchProfile: the semantic reading of MasterCV + Preferences.

Runs rarely (when the CV or preferences change, or on explicit request) rather than once
per scan, so it can afford the scoring model instead of the cheap one — quality here
propagates to every query of every future scan.

Two hard design rules, both learned from real failures:

1. **Titles must be short.** Sources match keywords with AND semantics (Adzuna's `what_and`
   plus our own filter), so every extra word multiplies restrictiveness. Measured against
   121 real opportunities on 2026-08-20: a 3-word query matched 35, a 4-word query matched
   0, a 5-word query matched 0. Sector and qualifier words therefore never go in a title —
   they'd guarantee zero results. They live in their own fields, feeding other layers.

2. **No hardcoded domain vocabulary** (standing user instruction). Nothing in this prompt
   names a field, industry or role. Everything is read off *this* candidate's own CV and
   their own words, so the whole pipeline stays correct if the profile ever changes.
"""

from dataclasses import dataclass
from datetime import datetime, timezone

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import MasterCV, Preferences, SearchProfile
from app.services import embeddings
from app.services.usage import record_usage

SYSTEM = """You turn a candidate's CV and their stated preferences into a structured search
profile that a job-sourcing pipeline will use. You are not writing prose: every field feeds a
different mechanical step, and a mistake in one field silently breaks that step.

`target_titles` — the job titles to actually search for on job boards. These are the most
important field and the easiest to get wrong:
- Each title MUST be at most 3 meaningful words (ignoring of/and/the). Job boards require
  EVERY word to appear, so a 4-word title reliably returns nothing at all.
- Write them as real job titles a recruiter would post, not descriptions of a wish.
  Good: "Chief AI Officer", "Head of Automation", "VP Engineering".
  Bad: "Head of AI Strategy Financial Services" (too long, mixes title with sector — returns
  nothing), "senior leadership role in tech" (not a title).
- NEVER put an industry, sector, or company-size word in a title. That is handled elsewhere.
- Cover the realistic ladder and the common synonyms for the same job, since employers name
  the same role differently. Include titles the candidate has held, the obvious next step,
  and equivalent titles at the same level.
- Order them best-first: the most likely to surface genuinely relevant roles goes first.
  Later ones may be dropped if the scan budget is tight.

`function_terms` — what the candidate actually does (their craft/discipline), as separate words
or short phrases. Used for context, not for queries.

`sector_terms` — the industries or business contexts they target. Used for context, NEVER in a
query (it would starve keyword matching).

`exclusion_terms` — words whose presence in a posting means it is clearly the wrong level or
kind of role for THIS candidate (for example, for a senior candidate, words marking entry-level
or trainee postings). These are passed to sources that support keyword exclusion. Only include
words you are confident about; an over-broad exclusion silently hides good roles.

Derive everything from the candidate's own CV and their own stated preferences below. Do not
apply any fixed idea of what field or seniority is "right"."""


@dataclass
class ProfileResult:
    profile: SearchProfile
    errors: list[str]


class SearchProfileOutput(BaseModel):
    target_titles: list[str] = Field(min_length=1)
    function_terms: list[str]
    sector_terms: list[str]
    exclusion_terms: list[str]


def build_profile_text(cv: MasterCV, prefs: Preferences) -> str:
    """The text that gets embedded and compared against job titles.

    Kept deliberately identical to the construction used to calibrate the relevance
    threshold (scratchpad/embed_calibration.py) — changing what goes in here shifts every
    similarity score, and would silently invalidate the configured threshold.
    """
    parts = [cv.summary or ""]
    for exp in (cv.experiences or [])[:3]:
        parts.append(f"{exp.get('role')} at {exp.get('company')}")
    parts.append(prefs.job_description or "")
    return "\n".join(p for p in parts if p)


def _significant_word_count(title: str) -> int:
    import re

    stop = {"of", "for", "and", "the", "a", "an", "to", "in", "at", "on", "&"}
    return len([w for w in re.findall(r"\w+", title.lower()) if w not in stop])


def _cv_digest(cv: MasterCV) -> str:
    parts = []
    if cv.summary:
        parts.append(f"Summary: {cv.summary}")
    for exp in (cv.experiences or [])[:5]:
        span = f"{exp.get('start_date') or '?'} - {exp.get('end_date') or 'present'}"
        parts.append(f"- {exp.get('role')} at {exp.get('company')} ({span})")
        for hl in (exp.get("highlights") or [])[:3]:
            parts.append(f"    - {hl}")
    if cv.skills:
        parts.append(f"Skills: {', '.join(cv.skills)}")
    return "\n".join(parts) or "(no CV on file)"


def rebuild_search_profile(db: Session) -> ProfileResult:
    """Regenerate the SearchProfile from the current CV + Preferences."""
    import anthropic

    cv = db.get(MasterCV, 1)
    prefs = db.get(Preferences, 1)
    if cv is None or prefs is None:
        raise ValueError("Upload a CV and set Preferences before building the search profile.")

    errors: list[str] = []
    user_content = (
        f"CANDIDATE CV\n{_cv_digest(cv)}\n\n"
        f"WHAT THEY WANT (their own words)\n{prefs.job_description or '(not specified)'}\n\n"
        f"PREFERRED LOCATIONS: {', '.join(prefs.locations) if prefs.locations else '(not specified)'}"
    )

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.parse(
        model=settings.scoring_model,
        max_tokens=2000,
        system=SYSTEM,
        messages=[{"role": "user", "content": user_content}],
        output_format=SearchProfileOutput,
    )
    record_usage(
        db,
        service="anthropic",
        operation="search_profile",
        model=settings.scoring_model,
        usage=response.usage,
        request_id=response._request_id,
    )
    out = response.parsed_output

    # Enforce the 3-word rule in code, not just in the prompt: a long title doesn't degrade
    # results, it silently guarantees zero of them, so it must never reach a source.
    titles, dropped = [], []
    for title in out.target_titles:
        (titles if _significant_word_count(title) <= 3 else dropped).append(title.strip())
    if dropped:
        errors.append(f"Dropped {len(dropped)} title(s) over 3 words: {', '.join(dropped)}")
    if not titles:
        raise ValueError("The model returned no usable (<=3 word) target titles.")

    profile_text = build_profile_text(cv, prefs)
    profile_embedding = embeddings.embed_one(profile_text)

    profile = db.get(SearchProfile, 1)
    if profile is None:
        profile = SearchProfile(id=1)
        db.add(profile)

    profile.target_titles = titles
    profile.function_terms = out.function_terms
    profile.sector_terms = out.sector_terms
    profile.exclusion_terms = out.exclusion_terms
    profile.profile_text = profile_text
    profile.profile_embedding = profile_embedding
    profile.embedding_model = embeddings.MODEL_NAME
    db.commit()

    return ProfileResult(profile=profile, errors=errors)


def long_titles(titles: list[str]) -> list[str]:
    """Titles over 3 significant words, which Adzuna's `what_and` will almost never match.

    Advisory for user-entered titles, not a rejection: since the lexical overlap filter was
    replaced by the semantic gate, a long title is only weak on Adzuna — Jooble and JSearch
    do their own fuzzier matching, so it can still return results there. Machine-generated
    titles are held to the stricter rule (see rebuild_search_profile); a human asking for
    something specific is not.
    """
    return [t for t in titles if _significant_word_count(t) > 3]


def update_profile(
    db: Session,
    *,
    target_titles: list[str],
    function_terms: list[str],
    sector_terms: list[str],
    exclusion_terms: list[str],
) -> SearchProfile:
    """Persist hand-edited fields. Marks the profile user-owned so it stops auto-rebuilding.

    The embedding is deliberately NOT recomputed: it represents *who the candidate is and
    what they want* (CV + job_description), while these fields represent *where to look*.
    To move the semantic anchor itself, edit `job_description` in Preferences — that's the
    field that feeds it.
    """
    profile = db.get(SearchProfile, 1)
    if profile is None:
        raise ValueError("No search profile yet — generate one first.")

    profile.target_titles = [t.strip() for t in target_titles if t.strip()]
    profile.function_terms = [t.strip() for t in function_terms if t.strip()]
    profile.sector_terms = [t.strip() for t in sector_terms if t.strip()]
    profile.exclusion_terms = [t.strip() for t in exclusion_terms if t.strip()]
    profile.user_edited = True
    db.commit()
    return profile


def _as_utc(dt: datetime | None) -> datetime | None:
    """SQLite drops tzinfo, so values read back are naive while freshly-set ones are aware.
    Comparing the two raises; treat naive values as the UTC they were written as."""
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def is_stale(profile: SearchProfile, cv: MasterCV, prefs: Preferences) -> bool:
    """True if the CV or preferences changed after this profile was generated.

    Without this the profile would silently keep sourcing against an old CV or old
    preferences — the user would edit what they're looking for and see no change in results.
    """
    generated = _as_utc(profile.generated_at)
    return any(
        (updated := _as_utc(src.updated_at)) and updated > generated for src in (cv, prefs)
    )


def get_or_build(db: Session) -> SearchProfile:
    """The current SearchProfile, (re)building it when missing or out of date.

    A newer CV or newer preferences always win, including over hand edits (user decision
    2026-08-20). Suspending the rebuild to protect edits was the wrong trade: it put friction
    in the common case (update the CV, expect the search to follow) to guard a rare one. The
    user is told when edits get replaced rather than being asked to act.
    """
    profile = db.get(SearchProfile, 1)
    if profile is None or not profile.target_titles:
        return rebuild_search_profile(db).profile

    cv, prefs = db.get(MasterCV, 1), db.get(Preferences, 1)
    if cv and prefs and is_stale(profile, cv, prefs):
        return rebuild_search_profile(db).profile
    return profile


def recompute_relevance(db: Session, profile: SearchProfile) -> int:
    """Re-score stored opportunities' relevance against a changed profile.

    Relevance is measured at ingest, so after the profile changes every not-yet-scored
    opportunity carries a number judged against the *old* profile — and scoring would then pay
    Sonnet for items the current profile would reject. Cheap to fix: each opportunity's vector
    is already stored, so this is pure cosine arithmetic, no model calls and no API cost.

    Only touches unscored rows. Already-scored ones keep their historical relevance: it's the
    number that justified spending on them at the time, and rewriting it would erase that.
    """
    from app.models import Opportunity, Score
    from app.services import embeddings

    if not profile.profile_embedding:
        return 0

    unscored = db.execute(
        select(Opportunity).where(
            Opportunity.id.not_in(select(Score.opportunity_id)),
            Opportunity.embedding.is_not(None),
        )
    ).scalars().all()

    for opp in unscored:
        opp.relevance = embeddings.cosine(profile.profile_embedding, opp.embedding)
    db.commit()
    return len(unscored)


def sync_after_profile_change(db: Session) -> tuple[bool, bool]:
    """Regenerate the search profile after the CV or preferences changed.

    Called from the CV/preferences endpoints so the effect lands where the cause is: the user
    saves a new CV and immediately sees the search terms follow, instead of finding stale ones
    until the next scan.

    Best-effort by design — a failure here (no API key, LLM down) must never block saving a CV.
    `get_or_build` retries at scan time anyway. Does nothing when no profile exists yet; the
    first scan builds it.

    Returns (rebuilt, edits_replaced).
    """
    existing = db.get(SearchProfile, 1)
    if existing is None or not existing.target_titles:
        return (False, False)
    had_edits = bool(existing.user_edited)
    try:
        result = rebuild_search_profile(db)
    except Exception:
        return (False, False)
    recompute_relevance(db, result.profile)
    return (True, had_edits)
