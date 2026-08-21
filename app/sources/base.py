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
