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
    # >=0.569, fit=1 averaged 0.269. Set deliberately below the measured optimum (~0.51) —
    # only 4 positive examples exist so far, so err toward paying to score a borderline item
    # rather than dropping a good one. Tighten as the labelled set grows.
    relevance_threshold: float = 0.45
    # Caps titles x locations per scan. JSearch's free tier is the binding constraint
    # (200 requests/month), so this is the knob to turn if scans get more frequent.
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
