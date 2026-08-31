"""ATS board-API connectors: one adapter per provider, all hitting a company's own public,
unauthenticated per-company board JSON endpoint (see PROJECT.md → Sourcing research →
Target-company career pages for the full rationale).

Deliberately does NOT implement `JobSource.search(query, location, ...)` — that interface is
built for query-driven aggregators (title x location cross product). ATS fetching is watch-list
driven: one call per watched company, independent of any query or location string, called once
per scan regardless of how many (title, location) pairs the aggregator side composes. Forcing it
through `search()` would either ignore the query/location params (confusing) or refetch the same
company's whole board once per query (wasteful — the board doesn't change based on the query).
`fetch_one()` below is the real entry point; see `services/sourcing.py::run_scan` for how it's
invoked once per company per scan.

Endpoint URLs and response shapes below were verified live (2026-08-21) against real companies
on each platform before writing this, not assumed from documentation alone — Greenhouse, Ashby,
SmartRecruiters and Recruitee against a populated real board; Lever and Workable against a live
endpoint returning a valid (at the time, empty) result, so their field names follow each
platform's long-stable public schema rather than a fresh populated example. All parsing below is
defensive (`.get(...)`, never indexes blindly) so an unexpected/missing field skips that one job
rather than failing the whole company's fetch.
"""

from sqlalchemy.orm import Session

from app.services.usage import record_usage
from app.sources.base import NormalizedJob, request_with_retry


def _fetch_greenhouse(token: str, db: Session) -> list[NormalizedJob]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs"
    response = request_with_retry("GET", url, params={"content": "true"}, timeout=20)
    record_usage(db, service="greenhouse", operation="ats_board_fetch")
    response.raise_for_status()
    jobs = []
    for j in response.json().get("jobs", []):
        jobs.append(
            NormalizedJob(
                external_id=str(j.get("id")),
                title=j.get("title", ""),
                company=j.get("company_name"),
                location=(j.get("location") or {}).get("name"),
                description=j.get("content"),
                url=j.get("absolute_url"),
                normalized_fields={"updated_at": j.get("updated_at")},
            )
        )
    return jobs


def _fetch_lever(token: str, db: Session) -> list[NormalizedJob]:
    url = f"https://api.lever.co/v0/postings/{token}"
    response = request_with_retry("GET", url, params={"mode": "json"}, timeout=20)
    record_usage(db, service="lever", operation="ats_board_fetch")
    response.raise_for_status()
    data = response.json()
    jobs = []
    if not isinstance(data, list):
        return jobs
    for j in data:
        categories = j.get("categories") or {}
        jobs.append(
            NormalizedJob(
                external_id=str(j.get("id")),
                title=j.get("text", ""),
                location=categories.get("location"),
                description=j.get("descriptionPlain"),
                url=j.get("hostedUrl"),
                normalized_fields={"team": categories.get("team"), "commitment": categories.get("commitment")},
            )
        )
    return jobs


def _fetch_ashby(token: str, db: Session) -> list[NormalizedJob]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{token}"
    response = request_with_retry("GET", url, timeout=20)
    record_usage(db, service="ashby", operation="ats_board_fetch")
    response.raise_for_status()
    jobs = []
    for j in response.json().get("jobs", []):
        jobs.append(
            NormalizedJob(
                external_id=str(j.get("id")),
                title=j.get("title", ""),
                location=j.get("location"),
                description=j.get("descriptionPlain"),
                url=j.get("jobUrl"),
                normalized_fields={"team": j.get("team"), "is_remote": j.get("isRemote")},
            )
        )
    return jobs


def _fetch_workable(token: str, db: Session) -> list[NormalizedJob]:
    url = f"https://apply.workable.com/api/v1/widget/accounts/{token}"
    response = request_with_retry("GET", url, timeout=20)
    record_usage(db, service="workable", operation="ats_board_fetch")
    response.raise_for_status()
    data = response.json()
    company_name = data.get("name")
    jobs = []
    for j in data.get("jobs", []):
        jobs.append(
            NormalizedJob(
                external_id=str(j.get("shortcode") or j.get("id")),
                title=j.get("title", ""),
                company=company_name,
                location=j.get("location") or None,
                url=j.get("url"),
                normalized_fields={"department": j.get("department")},
            )
        )
    return jobs


def _fetch_smartrecruiters(token: str, db: Session) -> list[NormalizedJob]:
    url = f"https://api.smartrecruiters.com/v1/companies/{token}/postings"
    response = request_with_retry("GET", url, params={"limit": 100}, timeout=20)
    record_usage(db, service="smartrecruiters", operation="ats_board_fetch")
    response.raise_for_status()
    jobs = []
    for j in response.json().get("content", []):
        loc = j.get("location") or {}
        jobs.append(
            NormalizedJob(
                external_id=str(j.get("id")),
                title=j.get("name", ""),
                company=(j.get("company") or {}).get("name"),
                location=loc.get("fullLocation"),
                # SmartRecruiters' public job page follows this convention; `ref` in the
                # payload is the API detail endpoint, not a human-facing URL.
                url=f"https://jobs.smartrecruiters.com/{token}/{j.get('id')}",
                normalized_fields={"remote": loc.get("remote"), "department": (j.get("department") or {}).get("label")},
            )
        )
    return jobs


def _fetch_recruitee(token: str, db: Session) -> list[NormalizedJob]:
    url = f"https://{token}.recruitee.com/api/offers/"
    response = request_with_retry("GET", url, timeout=20)
    record_usage(db, service="recruitee", operation="ats_board_fetch")
    response.raise_for_status()
    jobs = []
    for j in response.json().get("offers", []):
        jobs.append(
            NormalizedJob(
                external_id=str(j.get("id")),
                title=j.get("title", ""),
                company=j.get("company_name"),
                location=j.get("location"),
                description=j.get("description"),
                url=j.get("careers_apply_url"),
                normalized_fields={"remote": j.get("remote"), "department": j.get("department")},
            )
        )
    return jobs


_ADAPTERS = {
    "greenhouse": _fetch_greenhouse,
    "lever": _fetch_lever,
    "ashby": _fetch_ashby,
    "workable": _fetch_workable,
    "smartrecruiters": _fetch_smartrecruiters,
    "recruitee": _fetch_recruitee,
}


class ATSSource:
    """Not a `JobSource` — see module docstring. `name` values are the individual provider
    strings above, used as `Opportunity.source` so ATS-sourced rows are distinguishable from
    aggregator ones (`greenhouse`, `lever`, ... vs `adzuna`, `jooble`, `jsearch`)."""

    @staticmethod
    def fetch_one(provider: str, token: str, db: Session) -> list[NormalizedJob]:
        adapter = _ADAPTERS.get(provider)
        if adapter is None:
            raise ValueError(f"Unsupported ATS provider: {provider!r}")
        return adapter(token, db)
