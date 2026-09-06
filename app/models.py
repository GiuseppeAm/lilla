"""Core data model (PROJECT.md Section 4).

Personal scale: list/dict fields are stored as JSON columns rather than
normalized child tables. Revisit only if querying inside them becomes a need.
"""

from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class MasterCV(Base):
    """The single true profile, extracted from my CV PDF and editable."""

    __tablename__ = "master_cv"

    id: Mapped[int] = mapped_column(primary_key=True)
    contact: Mapped[dict] = mapped_column(JSON, default=dict)
    summary: Mapped[str | None] = mapped_column(Text)
    experiences: Mapped[list] = mapped_column(JSON, default=list)
    skills: Mapped[list] = mapped_column(JSON, default=list)
    education: Mapped[list] = mapped_column(JSON, default=list)
    achievements: Mapped[list] = mapped_column(JSON, default=list)
    languages: Mapped[list] = mapped_column(JSON, default=list)
    raw_text: Mapped[str | None] = mapped_column(Text)  # PyMuPDF extract, kept for re-structuring
    source_pdf_path: Mapped[str | None] = mapped_column(String(512))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now
    )


class Preferences(Base):
    """What I'm looking for. Single-row (id=1) at personal scale.

    Matching is affinity-first: a free-text `job_description` (+ the Master CV) drives relevance.
    `locations` and `ral_min` are guidance for Claude's scoring, not hard filters — the only
    hard rule left is `remote_ok` (location_filter.py, 2026-09-06).
    """

    __tablename__ = "preferences"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_description: Mapped[str | None] = mapped_column(Text)  # "describe the job you want"
    locations: Mapped[list] = mapped_column(JSON, default=list)
    # Country codes resolved from `locations` at save time (location_geocoding.py) — what
    # sourcing actually queries by; `locations` itself stays free-text for Claude's scoring.
    location_countries: Mapped[list] = mapped_column(JSON, default=list)
    ral_min: Mapped[int | None] = mapped_column(Integer)
    remote_ok: Mapped[bool] = mapped_column(Boolean, default=False)  # include full-remote postings
    # [{name, url, ats_provider, board_token}, ...] — the last two resolved at save-time
    target_companies: Mapped[list] = mapped_column(JSON, default=list)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now
    )


class SearchProfile(Base):
    """The semantic reading of MasterCV + Preferences that drives sourcing. Single-row (id=1).

    Replaces the old per-scan "compress everything into 3 query strings" step: that threw the
    analysis away every run, produced non-deterministic queries, and (measured 2026-08-20) left
    2 of 3 queries structurally unable to match anything. Here the analysis is done rarely,
    persisted, and inspectable; query strings are then composed from it deterministically.

    Each field feeds a different layer, deliberately:
      target_titles   -> the actual search queries (short, title-shaped, survive AND matching)
      exclusion_terms -> Adzuna's `what_exclude` param (free precision, no LLM cost)
      sector_terms    -> NOT put in queries (they starve keyword AND matching); context only
      profile_text    -> the text embedded for the semantic relevance gate
    """

    __tablename__ = "search_profile"

    id: Mapped[int] = mapped_column(primary_key=True)
    target_titles: Mapped[list] = mapped_column(JSON, default=list)
    function_terms: Mapped[list] = mapped_column(JSON, default=list)
    sector_terms: Mapped[list] = mapped_column(JSON, default=list)
    exclusion_terms: Mapped[list] = mapped_column(JSON, default=list)
    profile_text: Mapped[str | None] = mapped_column(Text)
    profile_embedding: Mapped[list | None] = mapped_column(JSON)
    embedding_model: Mapped[str | None] = mapped_column(String(128))
    # Set once the user hand-edits the profile. Suspends the automatic rebuild-on-stale-CV
    # behaviour: silently regenerating would wipe their edits. They're told it's out of date
    # and choose when to regenerate (PRODUCT.md: the human always has the final say).
    user_edited: Mapped[bool] = mapped_column(default=False)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now
    )


class Source(Base):
    """A registered JobSource connector and its runtime state."""

    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True)  # adzuna, jooble, arbeitnow
    enabled: Mapped[bool] = mapped_column(default=True)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    config: Mapped[dict] = mapped_column(JSON, default=dict)


class Opportunity(Base):
    """A normalized job posting from a source. De-duplicated by (source, external_id)."""

    __tablename__ = "opportunities"
    __table_args__ = (UniqueConstraint("source", "external_id", name="uq_source_extid"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(64))
    external_id: Mapped[str] = mapped_column(String(256))
    title: Mapped[str] = mapped_column(String(512))
    company: Mapped[str | None] = mapped_column(String(256))
    location: Mapped[str | None] = mapped_column(String(256))
    description: Mapped[str | None] = mapped_column(Text)
    salary: Mapped[str | None] = mapped_column(String(128))
    url: Mapped[str | None] = mapped_column(String(1024))
    normalized_fields: Mapped[dict] = mapped_column(JSON, default=dict)
    embedding: Mapped[list | None] = mapped_column(JSON)  # stored vector for cosine match
    relevance: Mapped[float | None] = mapped_column(Float)  # cosine vs SearchProfile, at ingest
    matched_query: Mapped[str | None] = mapped_column(String(256))  # which query surfaced it
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    score: Mapped["Score | None"] = relationship(
        back_populates="opportunity", uselist=False, cascade="all, delete-orphan"
    )
    rating: Mapped["Rating | None"] = relationship(
        back_populates="opportunity", uselist=False, cascade="all, delete-orphan"
    )
    application: Mapped["Application | None"] = relationship(
        back_populates="opportunity", uselist=False, cascade="all, delete-orphan"
    )


class Score(Base):
    """LLM-predicted fit for an opportunity."""

    __tablename__ = "scores"

    id: Mapped[int] = mapped_column(primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(
        ForeignKey("opportunities.id", ondelete="CASCADE"), unique=True
    )
    predicted_fit: Mapped[int] = mapped_column(Integer)  # 1–5
    rationale: Mapped[str | None] = mapped_column(Text)
    feature_breakdown: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    opportunity: Mapped[Opportunity] = relationship(back_populates="score")


class Rating(Base):
    """My explicit 1–5 rating — the feedback-loop signal."""

    __tablename__ = "ratings"

    id: Mapped[int] = mapped_column(primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(
        ForeignKey("opportunities.id", ondelete="CASCADE"), unique=True
    )
    user_score: Mapped[int] = mapped_column(Integer)  # 1–5
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    opportunity: Mapped[Opportunity] = relationship(back_populates="rating")


class Application(Base):
    """A staged application. Never auto-submitted (guardrail #2).

    Text, not files (2026-08-21 design call): the user copies each section into their own
    CV document by hand rather than LillA generating a PDF that tries to replicate that
    document's layout — sidesteps a real, previously-unverified risk (matching an arbitrary
    CV's fonts/margins/spacing programmatically) in favor of pure content generation, which
    is what the model is actually good at.
    """

    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(
        ForeignKey("opportunities.id", ondelete="CASCADE"), unique=True
    )
    tailored_summary: Mapped[str | None] = mapped_column(Text)
    # One entry per MasterCV.experiences item, same order, keyed by position (personal-scale
    # JSON convention — see module docstring): [{"highlights": [...]}, ...]. `company`/`role`/
    # dates aren't repeated here; they're facts, already correct, and never tailored.
    tailored_experiences: Mapped[list] = mapped_column(JSON, default=list)
    tailored_skills: Mapped[list] = mapped_column(JSON, default=list)
    cover_letter: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default="draft")
    # draft | ready_for_review | approved | archived
    gaps_flagged: Mapped[list] = mapped_column(JSON, default=list)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now
    )

    opportunity: Mapped[Opportunity] = relationship(back_populates="application")


class TasteProfile(Base):
    """Versioned, LLM-distilled summary of my likes/dislikes from ratings."""

    __tablename__ = "taste_profile"

    id: Mapped[int] = mapped_column(primary_key=True)
    version: Mapped[int] = mapped_column(Integer)
    summary: Mapped[str] = mapped_column(Text)
    ratings_count: Mapped[int] = mapped_column(Integer, default=0)
    calibration: Mapped[dict] = mapped_column(JSON, default=dict)  # predicted vs actual
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class UsageEvent(Base):
    """One outbound API call, for the cost-monitoring dashboard."""

    __tablename__ = "usage_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    service: Mapped[str] = mapped_column(String(32))  # anthropic, adzuna, jooble, resend, ...
    operation: Mapped[str] = mapped_column(String(64))  # cv_extraction, job_scoring, ...
    model: Mapped[str | None] = mapped_column(String(64))  # null for non-LLM calls
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cache_creation_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cache_read_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    request_id: Mapped[str | None] = mapped_column(String(128))
    ref: Mapped[str | None] = mapped_column(String(128))  # e.g. "master_cv:1"


class BudgetConfig(Base):
    """Monthly spend budget. Single-row (id=1)."""

    __tablename__ = "budget_config"

    id: Mapped[int] = mapped_column(primary_key=True)
    monthly_limit_usd: Mapped[float] = mapped_column(Float, default=20.0)
    warn_threshold_pct: Mapped[int] = mapped_column(Integer, default=80)


class ScanSchedule(Base):
    """When the autonomous market scan runs. Single-row (id=1).

    `days` is a list of ISO weekdays (0=Monday..6=Sunday). Empty means the scan
    is inert — no day is selected yet. `time_of_day` is compared against
    Europe/Rome local time (see app/services/scheduler.py); IT/FR share the
    same UTC offset so one timezone covers both.
    """

    __tablename__ = "scan_schedule"

    id: Mapped[int] = mapped_column(primary_key=True)
    days: Mapped[list] = mapped_column(JSON, default=list)
    time_of_day: Mapped[str] = mapped_column(String(5), default="06:00")  # "HH:MM", local time
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    last_run_summary: Mapped[dict | None] = mapped_column(JSON, default=None)
