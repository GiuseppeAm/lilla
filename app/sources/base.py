"""JobSource interface (guardrail #1: all sourcing goes through this).

Each connector wraps one legal, permitted API (Adzuna, Jooble, JSearch) and
returns results in one common shape so the rest of the pipeline (dedup,
scoring) doesn't need to know which source a job came from.
"""

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import httpx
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


def request_with_retry(method: str, url: str, *, retries: int = 1, backoff_seconds: float = 2.0, **kwargs) -> httpx.Response:
    """One outbound request, retried once on a transient failure (timeout or 503) before
    giving up — found live 2026-08-31: an early-morning scheduled scan hit an Adzuna 503 run
    and a TheirStack timeout, both plausibly load-related at 06:00. Callers still call
    response.raise_for_status() themselves; a persistent failure surfaces exactly as before."""
    for attempt in range(retries + 1):
        try:
            response = httpx.request(method, url, **kwargs)
        except httpx.TimeoutException:
            if attempt == retries:
                raise
            time.sleep(backoff_seconds)
            continue
        if response.status_code == 503 and attempt < retries:
            time.sleep(backoff_seconds)
            continue
        return response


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


# Reverse of resolve_country_hint, for connectors that need a human-readable location string
# rather than a code (Jooble/JSearch) — see query_composition.py, which derives one country
# per scan from the user's preferred cities instead of querying each city separately.
# English names, not the local-language ones ("Italy" not "Italia") — verified live 2026-09-06:
# Jooble matched real results on "Italy" but zero on "Italia" for the same query. Adzuna doesn't
# use this at all (see adzuna.py), so this only has to satisfy Jooble/JSearch.
_COUNTRY_DISPLAY_NAMES = {"it": "Italy", "fr": "France", "gb": "United Kingdom", "us": "United States"}


def country_display_name(country_code: str) -> str:
    return _COUNTRY_DISPLAY_NAMES.get(country_code, country_code.upper())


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
