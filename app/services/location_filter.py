"""Location gate: the only location fact still enforced as a hard rule is remote — a
full-remote posting is kept only if the candidate opted into full-remote
(Preferences.remote_ok). Everything else passes through for Claude's own `location_fit`
judgment in scoring.py, which already treats specific-city preference as guidance, not a
hard filter.

Rejecting a specific city here too (2026-09-06 decision, see PROJECT.md) duplicated that
judgment upstream, as a hard cutoff — the opposite of the project's "guidance, not rigid
exclusion" principle from day one. It also mattered less than it used to: query composition
now searches by country, not per preferred city (query_composition.py), so what actually
reaches this gate is already national in scope. Full-remote stays a hard rule because it
isn't a preference to weigh, it's a fact about the candidate's own availability.
"""

REMOTE_KEYWORDS = ["remote", "anywhere", "smart working", "full remote", "work from home", "telelavoro"]


def _contains_any(location: str, needles: list[str]) -> bool:
    loc = location.lower()
    return any(n.lower() in loc for n in needles)


def passes_location(location: str | None, remote_ok: bool) -> bool:
    if not location:
        return True  # unknown location: fail open rather than silently drop
    if _contains_any(location, REMOTE_KEYWORDS) and not remote_ok:
        return False
    return True
