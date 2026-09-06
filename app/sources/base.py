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
