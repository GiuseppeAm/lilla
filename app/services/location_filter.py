"""Location gate: keeps an opportunity only if it's in a preferred location, or is full-remote
and the candidate has opted into full-remote (Preferences.remote_ok).

Deterministic, not semantic (2026-08-21 decision, see PROJECT.md): whether a posting is "in
Milano" or "in Texas" is a categorical fact, not a fuzzy meaning a sentence embedding is built
to judge — cosine similarity has no reliable notion of geography. Plain substring matching,
same approach adzuna.py already uses to resolve a country from free-text location.

A specific foreign location that's neither preferred nor remote (e.g. a Paris or Texas office)
is dropped regardless of remote_ok: it's not the candidate's location and not open remotely.
"""

REMOTE_KEYWORDS = ["remote", "anywhere", "smart working", "full remote", "work from home", "telelavoro"]


def _contains_any(location: str, needles: list[str]) -> bool:
    loc = location.lower()
    return any(n.lower() in loc for n in needles)


def passes_location(location: str | None, preferred: list[str], remote_ok: bool) -> bool:
    if not preferred:
        return True  # no location preference set at all: nothing to filter on
    if not location:
        return True  # unknown location: fail open rather than silently drop
    if _contains_any(location, preferred):
        return True
    if remote_ok and _contains_any(location, REMOTE_KEYWORDS):
        return True
    return False
