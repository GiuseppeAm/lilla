"""Compose concrete (query, location) pairs from the SearchProfile. No LLM, no randomness.

Replaces the old `query_derivation.py`, which asked Haiku for 1-3 free-form query strings on
every single scan. Two problems that fixed:

1. **Locations were baked into the query.** Haiku attached one location to each query, so with
   three preferred locations the best query was only ever searched in one of them — the other
   two were never covered for it. Locations are a *parameter* of every source API, so they
   belong in the cross product, not in the query text.

2. **Queries were regenerated (differently) every run**, so results weren't reproducible and a
   bad query couldn't be corrected — only re-rolled.

Titles come pre-ordered best-first from the SearchProfile, and the cross product is emitted
title-major: when the budget cap bites, the strongest titles keep full location coverage rather
than every title losing most of its locations.
"""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Preferences, SearchProfile


@dataclass(frozen=True)
class ComposedQuery:
    query: str
    location: str | None


def compose_queries(profile: SearchProfile, prefs: Preferences) -> list[ComposedQuery]:
    # No stated location still means "search", just without a location filter.
    locations: list[str | None] = list(prefs.locations) if prefs.locations else [None]

    pairs = [
        ComposedQuery(query=title, location=location)
        for title in profile.target_titles
        for location in locations
    ]
    return pairs[: settings.max_queries_per_scan]


def get_queries(db: Session) -> list[ComposedQuery]:
    from app.services.search_profile import get_or_build

    prefs = db.get(Preferences, 1)
    if prefs is None:
        raise ValueError("Set Preferences before scanning.")
    return compose_queries(get_or_build(db), prefs)
