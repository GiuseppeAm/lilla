from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


def _connect_args() -> dict:
    if settings.database_url.startswith("sqlite"):
        return {"check_same_thread": False}
    return {}


engine = create_engine(settings.database_url, connect_args=_connect_args())
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    """FastAPI dependency: yield a session, always close it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_columns(table: str, columns: dict[str, str]) -> None:
    """Add columns to an already-existing table. create_all() only creates missing tables,
    it never alters existing ones — and there's no filesystem access to Railway's production
    SQLite volume to run a one-off ALTER TABLE the way local schema changes normally do, so
    additions have to apply themselves on startup instead."""
    with engine.connect() as conn:
        existing = {row[1] for row in conn.execute(text(f"PRAGMA table_info({table})"))}
        for name, ddl_type in columns.items():
            if name not in existing:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl_type}"))
        conn.commit()


def init_db() -> None:
    """Create the SQLite file's parent dir and all tables. Idempotent."""
    if settings.database_url.startswith("sqlite:///"):
        db_path = Path(settings.database_url.removeprefix("sqlite:///"))
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # Import models so they register on Base.metadata before create_all.
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _ensure_columns("scan_schedule", {"last_run_at": "DATETIME", "last_run_summary": "TEXT"})
    _ensure_columns("preferences", {"location_countries": "JSON"})
    _backfill_location_countries()


def _backfill_location_countries() -> None:
    """One-time catch-up for existing Preferences rows saved before location_countries
    existed (2026-09-06) — without this, a scan would find zero countries to search until the
    user happens to resave Preferences. Safe to run every startup: a no-op once populated."""
    from app.models import Preferences
    from app.services.location_geocoding import resolve_countries

    with SessionLocal() as db:
        prefs = db.get(Preferences, 1)
        if prefs is None or prefs.location_countries or not prefs.locations:
            return
        codes, _unresolved = resolve_countries(prefs.locations)
        if codes:
            prefs.location_countries = codes
            db.commit()
