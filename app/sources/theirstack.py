"""TheirStack connector (validation reopened 2026-08-21, promoted 2026-08-28 — see PROJECT.md).

Structured job-data API. Queried once per scan, not once per (title, location) pair like the
aggregators: a single call already expresses the whole target-title list server-side, so looping
it per query would just refetch the same thing repeatedly for no benefit.

**Filters sent are strictly limited to what the user actually configured.** No employee-count,
seniority, salary-floor, or company-type filter — none of those trace back to a real
Preferences/SearchProfile field, and the validation test proved the risk directly: an earlier
draft defaulted `max_employee_count` to 5000 and it silently hid the best result the test found
(NTT DATA Europe & Latam, 31,931 employees, 0.716 relevance — the highest score seen in this
project). See the user's own instruction, 2026-08-28: "se io non inserisco nelle preferenze
delle cose non inserirle."

Not a `JobSource` (same reasoning as `sources/ats.py`): its one-call-covers-everything shape
doesn't fit the `search(query, location, ...)` interface built for per-query aggregators.
"""

from sqlalchemy.orm import Session

from app.config import settings
from app.models import SearchProfile
from app.services.usage import record_usage
from app.sources.base import NormalizedJob, request_with_retry

URL = "https://api.theirstack.com/v1/jobs/search"
# API mechanics, not a preference: TheirStack requires at least one date/company filter per
# request, and a 30-day freshness window matches the project's weekly scan cadence.
POSTED_MAX_AGE_DAYS = 30


class TheirStackSource:
    name = "theirstack"

    @staticmethod
    def fetch(profile: SearchProfile, country_codes: list[str], db: Session, limit: int = 25) -> list[NormalizedJob]:
        body: dict = {
            "job_title_or": profile.target_titles,
            "posted_at_max_age_days": POSTED_MAX_AGE_DAYS,
            "limit": limit,
            "page": 0,
        }
        if profile.exclusion_terms:
            body["job_title_not"] = profile.exclusion_terms
        if country_codes:
            # Preferences.location_countries — resolved once at save time
            # (location_geocoding.py), not re-derived here.
            body["job_country_code_or"] = sorted(country_codes)

        headers = {
            "Authorization": f"Bearer {settings.theirstack_api_key}",
            "Content-Type": "application/json",
        }
        # 60s (raised from 30s 2026-08-31): a single call already expressing the whole
        # target-title list can run slower under load, and a live scan hit a 30s timeout.
        response = request_with_retry("POST", URL, headers=headers, json=body, timeout=60)
        # Raised on 401/402/403/429 (bad key, quota exhausted, rate limited) — caught by
        # run_scan's per-source try/except like every other connector, so an exhausted free
        # tier degrades that one source for this scan rather than failing the whole run.
        record_usage(db, service="theirstack", operation="job_search")
        response.raise_for_status()

        jobs = []
        for j in response.json().get("data", []):
            company_obj = j.get("company_object") or {}
            jobs.append(
                NormalizedJob(
                    external_id=str(j.get("id")),
                    title=j.get("job_title", ""),
                    company=j.get("company") or company_obj.get("name"),
                    location=j.get("location"),
                    description=j.get("description"),
                    url=j.get("url"),
                    normalized_fields={"employee_count": company_obj.get("employee_count")},
                )
            )
        return jobs
