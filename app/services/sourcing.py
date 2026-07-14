"""Sourcing orchestrator (Phase 2): derive search queries, call every JobSource,
normalize, dedup across sources, and persist new Opportunity rows.

Cross-source dedup: JSearch's `apply_options` lists the same job's listings across
publishers. We register those as alias URLs before processing Adzuna/Jooble, so a
job JSearch already surfaced isn't stored a second time under a different source.
"""

from dataclasses import dataclass, field
from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MasterCV, Opportunity, Preferences
from app.services.query_derivation import derive_search_queries
from app.sources.adzuna import AdzunaSource
from app.sources.base import JobSource, NormalizedJob
from app.sources.jooble import JoobleSource
from app.sources.jsearch import JSearchSource

# JSearch first: its apply_options give us alias URLs to catch the same job
# when Adzuna/Jooble surface it too.
SOURCES: list[JobSource] = [JSearchSource(), AdzunaSource(), JoobleSource()]


@dataclass
class ScanResult:
    queries_run: int = 0
    fetched_by_source: dict = field(default_factory=dict)
    new_opportunities: int = 0
    duplicates_skipped: int = 0
    errors: list[str] = field(default_factory=list)


def _normalize_url(url: str | None) -> str | None:
    if not url:
        return None
    parts = urlsplit(url)
    path = parts.path.rstrip("/").lower()
    return f"{parts.netloc.lower()}{path}"


def run_scan(db: Session) -> ScanResult:
    cv = db.get(MasterCV, 1)
    prefs = db.get(Preferences, 1)
    if cv is None or prefs is None:
        raise ValueError("Upload a CV and set Preferences before scanning.")

    result = ScanResult()
    seen_urls: set[str] = set()
    seen_ids: set[tuple[str, str]] = set()
    for src, ext_id, url in db.execute(
        select(Opportunity.source, Opportunity.external_id, Opportunity.url)
    ):
        seen_ids.add((src, ext_id))
        norm = _normalize_url(url)
        if norm:
            seen_urls.add(norm)

    queries = derive_search_queries(cv, prefs, db)
    result.queries_run = len(queries)

    for dq in queries:
        for source in SOURCES:
            try:
                jobs = source.search(dq.query, dq.location, db)
            except Exception as e:
                result.errors.append(f"{source.name} ({dq.query!r}): {e}")
                continue

            result.fetched_by_source[source.name] = (
                result.fetched_by_source.get(source.name, 0) + len(jobs)
            )
            for job in jobs:
                _ingest(db, source.name, job, seen_urls, seen_ids, result)

    db.commit()
    return result


def _ingest(
    db: Session,
    source_name: str,
    job: NormalizedJob,
    seen_urls: set[str],
    seen_ids: set[tuple[str, str]],
    result: ScanResult,
) -> None:
    primary_url = _normalize_url(job.url)
    alias_urls = [
        _normalize_url(opt.get("apply_link"))
        for opt in job.normalized_fields.get("apply_options", [])
    ]
    all_urls = [u for u in [primary_url, *alias_urls] if u]

    if primary_url and primary_url in seen_urls:
        result.duplicates_skipped += 1
        return

    if (source_name, job.external_id) in seen_ids:
        result.duplicates_skipped += 1
        return

    db.add(
        Opportunity(
            source=source_name,
            external_id=job.external_id,
            title=job.title,
            company=job.company,
            location=job.location,
            description=job.description,
            salary=job.salary,
            url=job.url,
            normalized_fields=job.normalized_fields,
        )
    )
    seen_urls.update(all_urls)
    seen_ids.add((source_name, job.external_id))
    result.new_opportunities += 1
