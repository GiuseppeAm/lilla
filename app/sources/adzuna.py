"""Adzuna connector. Official developer API: https://developer.adzuna.com/"""

from sqlalchemy.orm import Session

from app.config import settings
from app.services.usage import record_usage
from app.sources.base import JobSource, NormalizedJob, request_with_retry, resolve_country_hint

# Adzuna's endpoint is per-country (/v1/api/jobs/{country}/search/...) — the country is already
# scoped by the URL itself, so no separate "where" filter is needed now that query composition
# searches by country rather than by city (query_composition.py, 2026-09-06). Verified live:
# where="Italia" and no `where` at all return the identical count for the same query — the
# param was redundant, and dropping it also sidesteps a real footgun found the same day:
# Adzuna wants the Italian spelling ("Italia"), Jooble wants the English one ("Italy") for the
# exact same country, so a single shared display string can't satisfy both.

# Real listings found live 2026-08-31 turned out to be months-old and already closed
# (confirmed by the user directly on Adzuna's own site) — Adzuna doesn't prune stale postings
# promptly. Verified live 2026-09-06: max_days_old is honored (915 -> 393 results at 14 days
# for the same query). Matches TheirStack's own POSTED_MAX_AGE_DAYS.
MAX_DAYS_OLD = 30


def _format_salary(job: dict) -> str | None:
    lo, hi = job.get("salary_min"), job.get("salary_max")
    if not lo and not hi:
        return None
    if lo and hi and lo != hi:
        return f"{int(lo):,} - {int(hi):,}"
    return f"{int(lo or hi):,}"


class AdzunaSource(JobSource):
    name = "adzuna"

    def search(
        self,
        query: str,
        location: str | None,
        db: Session,
        exclude: list[str] | None = None,
    ) -> list[NormalizedJob]:
        country = resolve_country_hint(location)
        url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/1"
        params = {
            "app_id": settings.adzuna_app_id,
            "app_key": settings.adzuna_app_key,
            "results_per_page": 20,
            # what_and requires every query word to appear (order-independent) — plain
            # `what` matches on any single word, which let e.g. "Chief AI Officer" pull
            # in unrelated "Chief ..." titles.
            "what_and": query,
            "max_days_old": MAX_DAYS_OLD,
        }
        if exclude:
            params["what_exclude"] = " ".join(exclude)

        response = request_with_retry("GET", url, params=params, timeout=20)
        record_usage(db, service=self.name, operation="job_search", request_id=None)
        response.raise_for_status()
        data = response.json()

        jobs = []
        for job in data.get("results", []):
            jobs.append(
                NormalizedJob(
                    external_id=str(job["id"]),
                    title=job.get("title", ""),
                    company=(job.get("company") or {}).get("display_name"),
                    location=(job.get("location") or {}).get("display_name"),
                    description=job.get("description"),
                    salary=_format_salary(job),
                    url=job.get("redirect_url"),
                    normalized_fields={
                        "category": (job.get("category") or {}).get("label"),
                        "posted_at": job.get("created"),
                    },
                )
            )
        return jobs
