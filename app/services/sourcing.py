"""Sourcing orchestrator (Phase 2): derive search queries, call every JobSource,
normalize, dedup across sources, and persist new Opportunity rows.

Cross-source dedup: JSearch's `apply_options` lists the same job's listings across
publishers. We register those as alias URLs before processing Adzuna/Jooble, so a
job JSearch already surfaced isn't stored a second time under a different source.

Content dedup (title+company+location): URL/external_id dedup isn't enough — a source
can re-index the same real posting under a fresh ID/URL weeks later (observed live:
JSearch re-surfaced an identical "Talentus Global" listing over a month after the first
scan, with both a new external_id and a new URL). Deliberately keyed on all three fields
(not just title+company): some agencies broadcast one identical title across many real,
distinct openings in different cities (observed: the same "TEMPORARY CHIEF FINANCIAL
OFFICER" template posted once per Italian province by one staffing agency) — those are
genuine separate opportunities and must not be merged just because the title repeats.

Query-word-overlap filter: none of the three sources' own APIs reliably enforce strict
keyword matching (Adzuna's `what_and` does, but Jooble/JSearch expose no equivalent), so
every job is checked here, uniformly, against the same dynamically-derived query that
fetched it (no hardcoded vocabulary) — every significant query word must appear in the
job's title+description before it's stored. Zero-cost (no LLM call), applied before the
Haiku semantic pre-filter in services/scoring.py.
"""

import re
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
    query_mismatch_skipped: int = 0
    errors: list[str] = field(default_factory=list)


def _normalize_url(url: str | None) -> str | None:
    if not url:
        return None
    parts = urlsplit(url)
    path = parts.path.rstrip("/").lower()
    return f"{parts.netloc.lower()}{path}"


def _content_key(title: str, company: str | None, location: str | None) -> tuple[str, str, str]:
    return (title.strip().lower(), (company or "").strip().lower(), (location or "").strip().lower())


_STOPWORDS = {"of", "for", "and", "the", "a", "an", "to", "in", "at", "on", "&"}


def _significant_words(query: str) -> set[str]:
    words = re.findall(r"\w+", query.lower())
    return {w for w in words if w not in _STOPWORDS}


def _matches_query(job: NormalizedJob, query_words: set[str]) -> bool:
    if not query_words:
        return True
    text = f"{job.title} {job.description or ''}"
    return all(re.search(rf"\b{re.escape(w)}\b", text, re.IGNORECASE) for w in query_words)


def run_scan(db: Session) -> ScanResult:
    cv = db.get(MasterCV, 1)
    prefs = db.get(Preferences, 1)
    if cv is None or prefs is None:
        raise ValueError("Upload a CV and set Preferences before scanning.")

    result = ScanResult()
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

    queries = derive_search_queries(cv, prefs, db)
    result.queries_run = len(queries)

    for dq in queries:
        query_words = _significant_words(dq.query)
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
                if not _matches_query(job, query_words):
                    result.query_mismatch_skipped += 1
                    continue
                _ingest(db, source.name, job, seen_urls, seen_ids, seen_content, result)

    db.commit()
    return result


def _ingest(
    db: Session,
    source_name: str,
    job: NormalizedJob,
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
        )
    )
    seen_urls.update(all_urls)
    seen_ids.add((source_name, job.external_id))
    seen_content.add(content_key)
    result.new_opportunities += 1
