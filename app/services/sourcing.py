"""Sourcing orchestrator (Phase 2): compose queries, call every JobSource, normalize,
dedup, gate on semantic relevance, and persist new Opportunity rows.

Pipeline shape (reworked 2026-08-20, see PROJECT.md):

    SearchProfile (semantic, cached)  ->  query composition (deterministic)
      ->  sources  ->  dedup  ->  semantic relevance gate  ->  location gate  ->  Opportunity

Keyword strings survive only as the *transport* the source APIs demand — they accept nothing
else. The intelligence sits on either side of them: a semantic profile generates them, and a
semantic gate judges what comes back.

**Three independent channels feed the same gate+dedup+ingest pipeline**: the aggregator loop
(query x location cross product against Adzuna/Jooble/JSearch) is *discovery*; the ATS loop
(added 2026-08-21, see PROJECT.md → Sourcing research → Target-company career pages) is
*targeted surveillance* of the user's own watch-list, one fetch per company; TheirStack (added
2026-08-28) is a second discovery channel, one call per scan covering every target title at once
via its own structured filters. All additive, none a replacement for the others — every channel's
results still have to clear the same relevance and location gates.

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
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Opportunity, Preferences, SearchProfile
from app.services import semantic_filter
from app.services.location_filter import passes_location
from app.services.query_composition import get_queries
from app.services.search_profile import get_or_build
from app.sources.adzuna import AdzunaSource
from app.sources.ats import ATSSource
from app.sources.base import JobSource, NormalizedJob
from app.sources.jooble import JoobleSource
from app.sources.jsearch import JSearchSource
from app.sources.theirstack import TheirStackSource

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
    ats_companies_checked: int = 0
    errors: list[str] = field(default_factory=list)


def _normalize_url(url: str | None) -> str | None:
    if not url:
        return None
    parts = urlsplit(url)
    path = parts.path.rstrip("/").lower()
    return f"{parts.netloc.lower()}{path}"


def _content_key(title: str, company: str | None, location: str | None) -> tuple[str, str, str]:
    return (title.strip().lower(), (company or "").strip().lower(), (location or "").strip().lower())


def _safe_error(label: str, e: Exception) -> str:
    """Never interpolate str(e) into a result surfaced through the API: Adzuna/Jooble send their
    API key in the request URL, and httpx bakes query params into an HTTPStatusError's message —
    that string reaching an unauthenticated `/api/scan/run` response is a real credential leak
    (found in the 2026-08-28 pre-deployment review), not a hypothetical one. The exception type
    plus an HTTP status code (when there is one) is enough to diagnose from the UI."""
    status = getattr(getattr(e, "response", None), "status_code", None)
    detail = f"HTTP {status}" if status is not None else type(e).__name__
    return f"{label}: {detail}"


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

    relevance_state = {"warned": False}

    for cq in queries:
        for source in SOURCES:
            try:
                jobs = source.search(cq.query, cq.location, db, exclude=profile.exclusion_terms)
            except Exception as e:
                result.errors.append(_safe_error(f"{source.name} ({cq.query!r})", e))
                continue

            result.fetched_by_source[source.name] = (
                result.fetched_by_source.get(source.name, 0) + len(jobs)
            )
            _gate_and_ingest(db, source.name, jobs, cq.query, profile, prefs,
                              seen_urls, seen_ids, seen_content, result, relevance_state)

    # Second, independent channel: targeted surveillance of the user's own watch-list, not the
    # query x location cross product above — one fetch per company regardless of how many
    # queries/locations the aggregator side composes (see sources/ats.py module docstring).
    for company in prefs.target_companies or []:
        provider, token = company.get("ats_provider"), company.get("board_token")
        if not provider or not token:
            continue
        result.ats_companies_checked += 1
        try:
            jobs = ATSSource.fetch_one(provider, token, db)
        except Exception as e:
            result.errors.append(_safe_error(f"{provider} ({company.get('name')})", e))
            continue

        result.fetched_by_source[provider] = result.fetched_by_source.get(provider, 0) + len(jobs)
        for job in jobs:
            if not job.company:
                job.company = company.get("name")  # not every ATS payload echoes it back
        _gate_and_ingest(db, provider, jobs, f"[ATS] {company.get('name')}", profile, prefs,
                          seen_urls, seen_ids, seen_content, result, relevance_state)

    # Third, independent channel: TheirStack, one call per scan covering every target title at
    # once (see sources/theirstack.py module docstring) — optional, skipped outright with no key
    # configured, unlike the three core aggregators which are assumed always present.
    if settings.theirstack_api_key:
        try:
            jobs = TheirStackSource.fetch(profile, prefs.locations, db)
        except Exception as e:
            result.errors.append(_safe_error("theirstack", e))
            jobs = []
        if jobs:
            result.fetched_by_source["theirstack"] = (
                result.fetched_by_source.get("theirstack", 0) + len(jobs)
            )
            _gate_and_ingest(db, "theirstack", jobs, "[TheirStack]", profile, prefs,
                              seen_urls, seen_ids, seen_content, result, relevance_state)

    db.commit()
    return result


def _gate_and_ingest(
    db: Session,
    source_name: str,
    jobs: list[NormalizedJob],
    matched_query: str,
    profile: SearchProfile,
    prefs: Preferences,
    seen_urls: set[str],
    seen_ids: set[tuple[str, str]],
    seen_content: set[tuple[str, str, str]],
    result: ScanResult,
    relevance_state: dict,
) -> None:
    """Shared by both channels: semantic relevance gate -> location gate -> ingest."""
    if not jobs:
        return

    # Embedded in one batch per call: the model is far more efficient per title this way
    # than called once per job.
    rel = semantic_filter.score_titles(profile, [j.title for j in jobs])
    if rel.failed_open and not relevance_state["warned"]:
        result.errors.append(rel.error)
        relevance_state["warned"] = True

    for job, score, vector in zip(jobs, rel.scores, rel.vectors):
        if not semantic_filter.passes(score):
            result.low_relevance_skipped += 1
            continue
        if not passes_location(job.location, prefs.locations, prefs.remote_ok):
            result.location_filtered_skipped += 1
            continue
        _ingest(db, source_name, job, matched_query, score, vector,
                seen_urls, seen_ids, seen_content, result)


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

    opportunity = Opportunity(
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
    try:
        # A SAVEPOINT, not the outer transaction: a source can return the same job twice in one
        # response (seen live from TheirStack) with a key our in-memory checks above don't catch
        # (e.g. a different external_id or URL for what the DB's own unique constraint still
        # considers the same row). Without this, that one bad row poisons the whole batch and
        # every other opportunity from this scan is lost with it — found live 2026-08-28, not
        # hypothetical.
        with db.begin_nested():
            db.add(opportunity)
            db.flush()
    except IntegrityError:
        result.duplicates_skipped += 1
        return

    seen_urls.update(all_urls)
    seen_ids.add((source_name, job.external_id))
    seen_content.add(content_key)
    result.new_opportunities += 1
