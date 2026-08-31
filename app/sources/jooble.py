"""Jooble connector. Official developer API: https://jooble.org/api/about"""

from sqlalchemy.orm import Session

from app.config import settings
from app.services.usage import record_usage
from app.sources.base import JobSource, NormalizedJob, request_with_retry


class JoobleSource(JobSource):
    name = "jooble"

    def search(
        self,
        query: str,
        location: str | None,
        db: Session,
        exclude: list[str] | None = None,  # Jooble's API has no exclusion parameter
    ) -> list[NormalizedJob]:
        url = f"https://jooble.org/api/{settings.jooble_api_key}"
        body = {"keywords": query, "location": location or ""}

        response = request_with_retry("POST", url, json=body, timeout=20)
        record_usage(db, service=self.name, operation="job_search", request_id=None)
        response.raise_for_status()
        data = response.json()

        jobs = []
        for job in data.get("jobs", []):
            jobs.append(
                NormalizedJob(
                    external_id=str(job["id"]),
                    title=job.get("title", ""),
                    company=job.get("company") or None,
                    location=job.get("location"),
                    description=job.get("snippet"),
                    salary=job.get("salary") or None,
                    url=job.get("link"),
                    normalized_fields={
                        "origin_site": job.get("source"),
                        "contract_type": job.get("type") or None,
                        "posted_at": job.get("updated"),
                    },
                )
            )
        return jobs
