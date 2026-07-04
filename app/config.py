from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App configuration, loaded from environment / .env. See .env.example."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_env: str = "development"
    database_url: str = "sqlite:///./data/lillai.db"

    # Populated in later phases; optional at Phase 0.
    anthropic_api_key: str | None = None
    fit_notify_threshold: int = 4
    lillai_api_key: str | None = None


settings = Settings()
