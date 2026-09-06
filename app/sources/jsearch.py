"""JSearch connector (OpenWeb Ninja, via RapidAPI). See PROJECT.md → Sourcing research
for the accepted-tradeoff rationale (Google-for-Jobs/LinkedIn/Indeed provenance).

Uses the v2 endpoint — /search (v1) 404s under the current subscription, and v2's
response shape differs from v1 (jobs live at data.jobs, not a flat data list).
"""

from sqlalchemy.orm import Session

from app.config import settings
from app.services.location_geocoding import country_display_name
from app.services.usage import record_usage
from app.sources.base import JobSource, NormalizedJob, request_with_retry


def _format_salary(job: dict) -> str | None:
    if job.get("job_salary_string"):
        return job["job_salary_string"]
    lo, hi = job.get("job_min_salary"), job.get("job_max_salary")
    if not lo and not hi:
        return None
    if lo and hi and lo != hi:
        return f"{int(lo):,} - {int(hi):,}"
    return f"{int(lo or hi):,}"


class JSearchSource(JobSource):
    name = "jsearch"

    def search(
        self,
        query: str,
        location: str | None,
        db: Session,
        exclude: list[str] | None = None,  # JSearch's API has no exclusion parameter
    ) -> list[NormalizedJob]:
        url = "https://jsearch.p.rapidapi.com/search-v2"
        headers = {
            "X-RapidAPI-Key": settings.jsearch_api_key,
            "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
        }
        # location is an ISO country code (query_composition.py) — same English-name
        # requirement verified for Jooble applies here too (Google-for-Jobs-based).
        full_query = f"{query} in {country_display_name(location)}" if location else query
        # "month" instead of "all" (2026-09-06): stale/closed listings were surfacing days-old
        # scans later still marked open. Not yet verified live against a real response — the
        # month's quota was already exhausted when this shipped; confirm accepted values and
        # behavior once it resets.
        params = {"query": full_query, "num_pages": "1", "date_posted": "month"}

        response = request_with_retry("GET", url, headers=headers, params=params, timeout=25)
        record_usage(db, service=self.name, operation="job_search", request_id=None)
        response.raise_for_status()
        jobs_raw = response.json().get("data", {}).get("jobs", [])

        jobs = []
        for job in jobs_raw:
            jobs.append(
                NormalizedJob(
                    external_id=job["job_id"],
                    title=job.get("job_title", ""),
                    company=job.get("employer_name"),
                    location=job.get("job_location"),
                    description=job.get("job_description"),
                    salary=_format_salary(job),
                    url=job.get("job_apply_link"),
                    normalized_fields={
                        "employment_type": job.get("job_employment_type"),
                        "is_remote": job.get("job_is_remote"),
                        "posted_at": job.get("job_posted_at"),
                        # apply_options: same job's listings across publishers — used
                        # for cross-source dedup against Adzuna/Jooble in sourcing.py.
                        "apply_options": job.get("apply_options") or [],
                    },
                )
            )
        return jobs
