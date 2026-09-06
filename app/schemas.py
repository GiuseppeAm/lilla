"""Pydantic schemas. `MasterCVData` is used both as the LLM structured-output
target (extraction) and as the API request/response body for editing."""

from datetime import datetime

from pydantic import BaseModel


class Contact(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    links: list[str] = []


class Experience(BaseModel):
    company: str | None = None
    role: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    location: str | None = None
    highlights: list[str] = []


class Education(BaseModel):
    institution: str | None = None
    degree: str | None = None
    field: str | None = None
    start_date: str | None = None
    end_date: str | None = None


class Language(BaseModel):
    language: str | None = None
    proficiency: str | None = None


class MasterCVData(BaseModel):
    contact: Contact = Contact()
    summary: str | None = None
    experiences: list[Experience] = []
    skills: list[str] = []
    education: list[Education] = []
    achievements: list[str] = []
    languages: list[Language] = []


class MasterCVOut(MasterCVData):
    id: int
    source_pdf_path: str | None = None
    extraction_skipped: bool = False
    # Set on save: the search profile follows the CV, so the UI can say so.
    search_profile_rebuilt: bool = False
    search_profile_edits_replaced: bool = False


class TargetCompany(BaseModel):
    name: str
    url: str
    # Resolved at save-time (see services/ats_resolver.py) — None means no supported ATS was
    # detected, surfaced honestly in the UI rather than silently falling back to scraping.
    ats_provider: str | None = None
    board_token: str | None = None


class PreferencesData(BaseModel):
    job_description: str | None = None  # "describe the job you want"
    locations: list[str] = []           # guidance for scoring, not a hard filter
    ral_min: int | None = None          # guidance for scoring, not a hard filter
    remote_ok: bool = False             # include full-remote postings outside `locations`
    target_companies: list[TargetCompany] = []  # career pages to watch directly


class PreferencesOut(PreferencesData):
    id: int
    # Country codes resolved from `locations` at save time — what sourcing actually queries by.
    location_countries: list[str] = []
    search_profile_rebuilt: bool = False
    search_profile_edits_replaced: bool = False


class UsageEventOut(BaseModel):
    created_at: datetime
    service: str
    operation: str
    model: str | None
    input_tokens: int
    output_tokens: int
    cost_usd: float


class UsageGroup(BaseModel):
    label: str
    cost_usd: float
    calls: int


class UsageSummary(BaseModel):
    today_usd: float
    month_usd: float
    calls_this_month: int
    by_model: list[UsageGroup]
    by_service: list[UsageGroup]
    budget_usd: float
    warn_threshold_pct: int
    recent: list[UsageEventOut]


class BudgetData(BaseModel):
    monthly_limit_usd: float
    warn_threshold_pct: int = 80


class BudgetOut(BudgetData):
    id: int


class ScheduleData(BaseModel):
    days: list[int] = []  # ISO weekday: 0=Monday..6=Sunday
    time_of_day: str = "06:00"  # "HH:MM", local time


class ScheduleOut(ScheduleData):
    id: int
    last_run_at: datetime | None = None
    last_run_summary: dict | None = None


class ScanResultOut(BaseModel):
    queries_run: int
    fetched_by_source: dict[str, int]
    new_opportunities: int
    duplicates_skipped: int
    low_relevance_skipped: int
    location_filtered_skipped: int
    ats_companies_checked: int
    errors: list[str]


class OpportunityOut(BaseModel):
    id: int
    source: str
    external_id: str
    title: str
    company: str | None
    location: str | None
    description: str | None
    salary: str | None
    url: str | None
    normalized_fields: dict
    fetched_at: datetime
    predicted_fit: int | None = None
    rationale: str | None = None
    feature_breakdown: dict | None = None
    # A score is a judgement against the search profile *as it stood that day*. Rather than
    # invalidating older scores when the profile changes, the date is surfaced next to the
    # reasoning so it can be read in context (user decision 2026-08-21).
    scored_at: datetime | None = None


class ScoringResultOut(BaseModel):
    scored: int
    skipped_low_relevance: int
    skipped_location: int
    errors: list[str]


class NotifyResultOut(BaseModel):
    sent: bool
    count: int
    errors: list[str]


class TailoredExperienceOut(BaseModel):
    highlights: list[str]


class ApplicationOut(BaseModel):
    opportunity_id: int
    tailored_summary: str | None
    tailored_experiences: list[TailoredExperienceOut]
    tailored_skills: list[str]
    cover_letter: str | None
    gaps_flagged: list[str]
    status: str
    updated_at: datetime


class SearchProfileData(BaseModel):
    target_titles: list[str]
    function_terms: list[str]
    sector_terms: list[str]
    exclusion_terms: list[str]


class SearchProfileOut(SearchProfileData):
    generated_at: datetime
    user_edited: bool
    stale: bool  # CV/preferences changed after this profile was generated
    query_count: int  # titles x locations actually sent to each source
    long_titles: list[str]  # >3 words: weak on Adzuna's AND matching, advisory only
