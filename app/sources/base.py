"""JobSource interface (guardrail #1: all sourcing goes through this).

Each connector wraps one legal, permitted API (Adzuna, Jooble, JSearch) and
returns results in one common shape so the rest of the pipeline (dedup,
scoring) doesn't need to know which source a job came from.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from sqlalchemy.orm import Session


@dataclass
class NormalizedJob:
    external_id: str
    title: str
    company: str | None = None
    location: str | None = None
    description: str | None = None
    salary: str | None = None
    url: str | None = None
    normalized_fields: dict = field(default_factory=dict)


# Shared across connectors that need a country code from a free-text location string
# (Adzuna's per-country endpoint, TheirStack's job_country_code_or). "remote" isn't a place,
# so it falls through to the default rather than being treated as a hint.
_DEFAULT_COUNTRY = "it"
_COUNTRY_HINTS = {
    "italy": "it", "italia": "it", "milano": "it", "milan": "it", "roma": "it", "rome": "it",
    "france": "fr", "paris": "fr", "parigi": "fr",
    "uk": "gb", "united kingdom": "gb", "london": "gb", "britain": "gb",
    "usa": "us", "united states": "us",
}


def resolve_country_hint(location: str | None) -> str:
    """Lowercase ISO 2-letter country code guessed from a free-text location string."""
    if not location:
        return _DEFAULT_COUNTRY
    loc_lower = location.lower()
    if "remote" in loc_lower:
        return _DEFAULT_COUNTRY
    for hint, country in _COUNTRY_HINTS.items():
        if hint in loc_lower:
            return country
    return _DEFAULT_COUNTRY


class JobSource(ABC):
    """One legal job-search API. `name` matches Opportunity.source / usage_events.service."""

    name: str

    @abstractmethod
    def search(
        self,
        query: str,
        location: str | None,
        db: Session,
        exclude: list[str] | None = None,
    ) -> list[NormalizedJob]:
        """Search for jobs matching `query` (+ optional `location`).

        `exclude` holds profile-derived terms marking clearly wrong-level postings. It's a
        best-effort hint: connectors whose API has no exclusion parameter ignore it, and the
        semantic filter catches those cases downstream anyway.

        Must record its own API-call cost via services.usage.record_usage before
        returning, even on zero-cost (non-LLM) calls, so the Costi dashboard sees
        every outbound call.
        """
        raise NotImplementedError
