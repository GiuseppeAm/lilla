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

    # Populated in later phases.
    fit_notify_threshold: int = 4
    lillai_api_key: str | None = None


settings = Settings()
