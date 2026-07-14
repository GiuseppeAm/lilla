"""Turn the Master CV + Preferences.job_description into keyword-style search
queries the job-board APIs can actually use. Job boards want short keyword
strings, not prose — this bridges the affinity-first free-text preference
into something Adzuna/Jooble/JSearch's `what`/`keywords`/`query` params expect.

Uses the cheap prefilter model (Haiku): short input, short output, run once
per scan, not per-opportunity — no need for the heavier scoring model here.
"""

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.models import MasterCV, Preferences
from app.services.usage import record_usage

SYSTEM = """You turn a candidate's profile and job preferences into search queries for
job-board APIs (like Adzuna, Jooble, JSearch).

Job-board search fields want short keyword phrases, not full sentences — e.g.
"AI Director" or "Head of Automation", not "I am looking for a role where I can
lead AI transformation".

Produce 1 to 3 distinct queries that together cover the candidate's realistic
target roles. Each query should be a short, keyword-style role/title phrase (2-5
words) that a recruiter would actually type into a search box. Prefer titles the
candidate has held or that are clear evolutions of their trajectory, and titles
implied by their stated preferences. Don't invent an unrelated field.

For each query, also propose a `location` string if the candidate's locations or
description imply one (a city or "remote"); otherwise leave it null. If the
candidate listed multiple locations, you may vary the location across queries
rather than repeating the same one three times."""


class DerivedQuery(BaseModel):
    query: str
    location: str | None = None


class DerivedQueries(BaseModel):
    queries: list[DerivedQuery]


def derive_search_queries(cv: MasterCV, prefs: Preferences, db: Session) -> list[DerivedQuery]:
    """Ask Haiku for 1-3 search queries. Falls back to a naive query if the
    LLM call fails or no API key is set — sourcing should never hard-fail here."""
    import anthropic

    profile_bits = []
    if cv.experiences:
        first = cv.experiences[0]
        profile_bits.append(f"Current/most recent role: {first.get('role')} at {first.get('company')}")
    if cv.summary:
        profile_bits.append(f"Summary: {cv.summary}")
    if cv.skills:
        profile_bits.append(f"Skills: {', '.join(cv.skills[:15])}")
    profile_text = "\n".join(profile_bits) or "(no CV on file)"

    user_content = (
        f"CANDIDATE PROFILE:\n{profile_text}\n\n"
        f"WHAT THEY WANT (their own words):\n{prefs.job_description or '(not specified)'}\n\n"
        f"PREFERRED LOCATIONS: {', '.join(prefs.locations) if prefs.locations else '(not specified)'}"
    )

    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        response = client.messages.parse(
            model=settings.prefilter_model,
            max_tokens=1024,
            system=SYSTEM,
            messages=[{"role": "user", "content": user_content}],
            output_format=DerivedQueries,
        )
        record_usage(
            db,
            service="anthropic",
            operation="query_derivation",
            model=settings.prefilter_model,
            usage=response.usage,
            request_id=response._request_id,
        )
        queries = response.parsed_output.queries
        if queries:
            return queries[:3]
    except Exception:
        pass

    # Fallback: no LLM available — use the most recent role title, or a generic term.
    fallback_query = "manager"
    if cv.experiences and cv.experiences[0].get("role"):
        fallback_query = cv.experiences[0]["role"]
    fallback_location = prefs.locations[0] if prefs.locations else None
    return [DerivedQuery(query=fallback_query, location=fallback_location)]
