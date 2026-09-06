from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App configuration, loaded from environment / .env. See .env.example."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_env: str = "development"
    database_url: str = "sqlite:///./data/lillai.db"
    cv_dir: str = "./data/cv"

    # LLM
    anthropic_api_key: str | None = None
    extraction_model: str = "claude-sonnet-5"  # structured CV extraction (Phase 1)
    prefilter_model: str = "claude-haiku-4-5"  # cheap bulk work: query derivation, pre-filter
    scoring_model: str = "claude-sonnet-5"  # opportunity affinity scoring (Phase 3)

    # Job sources (Phase 2)
    adzuna_app_id: str | None = None
    adzuna_app_key: str | None = None
    jooble_api_key: str | None = None
    jsearch_api_key: str | None = None
    theirstack_api_key: str | None = None  # validation test only, see PROJECT.md Next actions

    # Sourcing / semantic relevance
    # Threshold calibrated 2026-08-20 on 121 already-scored opportunities: fit>=3 scored
    # >=0.569, fit=1 averaged 0.269. Originally set to 0.45, deliberately below the measured
    # optimum (~0.51) since only 4 positive examples existed at the time. Lowered further to
    # 0.35 2026-09-06 at the user's request (more candidates to review manually, even
    # unnotified ones) — live-tested first: on a real 40-candidate sample, everything newly
    # let through by 0.35 scored fit 1-2 with Sonnet, none reached the fit>=3 notify bar. Not
    # a precision win, a deliberate "show me more" choice; revisit if the labelled set grows.
    relevance_threshold: float = 0.35
    # Caps titles x locations per scan. No longer the binding constraint it once was: query
    # composition now searches one country per scan instead of one call per preferred city
    # (query_composition.py, 2026-09-06), so a 12-title profile needs only 12 queries — well
    # under this cap. Only matters again if target_titles grows past ~24.
    max_queries_per_scan: int = 24

    # Notifications (Phase 4) — Resend HTTPS API (see notify.py's module docstring for why,
    # switched from Gmail SMTP/OAuth 2026-08-31). resend_from_address stays the sandbox
    # default unless a custom domain is later verified with Resend.
    resend_api_key: str | None = None
    resend_from_address: str = "onboarding@resend.dev"
    notify_email_to: str | None = None
    fit_notify_threshold: int = 3

    # Phase 7 — shared-password HTTP Basic Auth (app/auth.py). Unset lillai_api_key = auth
    # disabled (local dev default); set once deployed somewhere reachable beyond localhost.
    lillai_api_key: str | None = None
    lillai_username: str = "lilla"


settings = Settings()
