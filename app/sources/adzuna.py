"""Adzuna connector. Official developer API: https://developer.adzuna.com/"""

import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.services.usage import record_usage
from app.sources.base import JobSource, NormalizedJob

# Adzuna's endpoint is per-country (/v1/api/jobs/{country}/search/...), not a single
# global search — a "where" filter has to agree with that country or it returns 0
# results (e.g. country=it + where=Paris matches nothing). Resolve a country from the
# derived location; "remote" isn't a place Adzuna understands, so drop the where
# filter for it and just search the default country broadly.
_DEFAULT_COUNTRY = "it"
_COUNTRY_HINTS = {
    "italy": "it", "italia": "it", "milano": "it", "milan": "it", "roma": "it", "rome": "it",
    "france": "fr", "paris": "fr", "parigi": "fr",
    "uk": "gb", "united kingdom": "gb", "london": "gb", "britain": "gb",
    "usa": "us", "united states": "us",
}


def _resolve_country(location: str | None) -> str:
    if not location:
        return _DEFAULT_COUNTRY
    loc_lower = location.lower()
    if "remote" in loc_lower:
        return _DEFAULT_COUNTRY
    for hint, country in _COUNTRY_HINTS.items():
        if hint in loc_lower:
            return country
    return _DEFAULT_COUNTRY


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
        country = _resolve_country(location)
        url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/1"
        params = {
            "app_id": settings.adzuna_app_id,
            "app_key": settings.adzuna_app_key,
            "results_per_page": 20,
            # what_and requires every query word to appear (order-independent) — plain
            # `what` matches on any single word, which let e.g. "Chief AI Officer" pull
            # in unrelated "Chief ..." titles.
            "what_and": query,
        }
        if exclude:
            params["what_exclude"] = " ".join(exclude)
        if location and "remote" not in location.lower():
            params["where"] = location

        response = httpx.get(url, params=params, timeout=20)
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
