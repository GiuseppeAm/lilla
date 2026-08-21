"""Sourcing orchestrator (Phase 2): compose queries, call every JobSource, normalize,
dedup, gate on semantic relevance, and persist new Opportunity rows.

Pipeline shape (reworked 2026-08-20, see PROJECT.md):

    SearchProfile (semantic, cached)  ->  query composition (deterministic)
      ->  sources  ->  dedup  ->  semantic relevance gate  ->  location gate  ->  Opportunity

Keyword strings survive only as the *transport* the source APIs demand — they accept nothing
else. The intelligence sits on either side of them: a semantic profile generates them, and a
semantic gate judges what comes back.

**Dedup** runs on three keys, each catching a case the others miss:
  - normalized URL, plus JSearch's `apply_options` alias URLs (same job across publishers)
  - (source, external_id)
  - title+company+location, for when a source re-indexes the same posting under a fresh id.
    Location is part of the key on purpose: one agency posting an identical title across nine
    Italian provinces is nine real openings, not one duplicate.
"""

from dataclasses import dataclass, field
from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Opportunity, Preferences
from app.services import semantic_filter
from app.services.location_filter import passes_location
from app.services.query_composition import get_queries
from app.services.search_profile import get_or_build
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
    low_relevance_skipped: int = 0
    location_filtered_skipped: int = 0
    errors: list[str] = field(default_factory=list)


def _normalize_url(url: str | None) -> str | None:
    if not url:
        return None
    parts = urlsplit(url)
    path = parts.path.rstrip("/").lower()
    return f"{parts.netloc.lower()}{path}"


def _content_key(title: str, company: str | None, location: str | None) -> tuple[str, str, str]:
    return (title.strip().lower(), (company or "").strip().lower(), (location or "").strip().lower())


def run_scan(db: Session) -> ScanResult:
    prefs = db.get(Preferences, 1)
    if prefs is None:
        raise ValueError("Upload a CV and set Preferences before scanning.")

    profile = get_or_build(db)
    queries = get_queries(db)

    result = ScanResult(queries_run=len(queries))
    seen_urls: set[str] = set()
    seen_ids: set[tuple[str, str]] = set()
    seen_content: set[tuple[str, str, str]] = set()
    for src, ext_id, url, title, company, location in db.execute(
        select(
            Opportunity.source,
            Opportunity.external_id,
            Opportunity.url,
            Opportunity.title,
            Opportunity.company,
            Opportunity.location,
        )
    ):
        seen_ids.add((src, ext_id))
        norm = _normalize_url(url)
        if norm:
            seen_urls.add(norm)
        seen_content.add(_content_key(title, company, location))

    relevance_warned = False

    for cq in queries:
        for source in SOURCES:
            try:
                jobs = source.search(cq.query, cq.location, db, exclude=profile.exclusion_terms)
            except Exception as e:
                result.errors.append(f"{source.name} ({cq.query!r}): {e}")
                continue

            result.fetched_by_source[source.name] = (
                result.fetched_by_source.get(source.name, 0) + len(jobs)
            )
            if not jobs:
                continue

            # Embedded in one batch per source call: the model is far more efficient per
            # title this way than called once per job.
            rel = semantic_filter.score_titles(profile, [j.title for j in jobs])
            if rel.failed_open and not relevance_warned:
                result.errors.append(rel.error)
                relevance_warned = True

            for job, score, vector in zip(jobs, rel.scores, rel.vectors):
                if not semantic_filter.passes(score):
                    result.low_relevance_skipped += 1
                    continue
                if not passes_location(job.location, prefs.locations, prefs.remote_ok):
                    result.location_filtered_skipped += 1
                    continue
                _ingest(db, source.name, job, cq.query, score, vector,
                        seen_urls, seen_ids, seen_content, result)

    db.commit()
    return result


def _ingest(
    db: Session,
    source_name: str,
    job: NormalizedJob,
    matched_query: str,
    relevance: float,
    vector: list[float] | None,
    seen_urls: set[str],
    seen_ids: set[tuple[str, str]],
    seen_content: set[tuple[str, str, str]],
    result: ScanResult,
) -> None:
    primary_url = _normalize_url(job.url)
    alias_urls = [
        _normalize_url(opt.get("apply_link"))
        for opt in job.normalized_fields.get("apply_options", [])
    ]
    all_urls = [u for u in [primary_url, *alias_urls] if u]
    content_key = _content_key(job.title, job.company, job.location)

    if primary_url and primary_url in seen_urls:
        result.duplicates_skipped += 1
        return

    if (source_name, job.external_id) in seen_ids:
        result.duplicates_skipped += 1
        return

    if content_key in seen_content:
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
            embedding=vector,
            relevance=relevance,
            matched_query=matched_query,
        )
    )
    seen_urls.update(all_urls)
    seen_ids.add((source_name, job.external_id))
    seen_content.add(content_key)
    result.new_opportunities += 1
