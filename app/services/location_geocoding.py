"""Local city/country resolution — replaces the old hand-picked `_COUNTRY_HINTS` dictionary
(app/sources/base.py, retired 2026-09-06) that only recognized a handful of cities and
silently defaulted to Italy for anything else (found live: "Berlino" resolved to Italy).

Runs entirely offline against a bundled GeoNames extract (app/geodata/, CC BY 4.0) — no
external API call, no new runtime dependency, resolution happens once when Preferences are
saved (services/sourcing.py and friends then read the cached `Preferences.location_countries`,
never re-resolving per scan).
"""

import json
from pathlib import Path

_DATA_DIR = Path(__file__).resolve().parent.parent / "geodata"

_cities_index: dict[str, list[dict]] | None = None
_countries: dict[str, str] | None = None

# The world has ~195 countries — small and stable enough that a hand-maintained translation
# table here doesn't have the scaling problem the old per-city dictionary did. Covers the
# languages a LillA user is likely to type a country name in.
_COUNTRY_NAME_ALIASES = {
    "italia": "IT", "francia": "FR", "germania": "DE", "spagna": "ES", "regno unito": "GB",
    "inghilterra": "GB", "stati uniti": "US", "svizzera": "CH", "austria": "AT",
    "paesi bassi": "NL", "olanda": "NL", "belgio": "BE", "portogallo": "PT", "irlanda": "IE",
    "polonia": "PL", "svezia": "SE", "norvegia": "NO", "danimarca": "DK", "finlandia": "FI",
    "grecia": "GR",
}


def _load_cities() -> dict[str, list[dict]]:
    global _cities_index
    if _cities_index is None:
        with open(_DATA_DIR / "cities.json", encoding="utf-8") as f:
            raw = json.load(f)
        index: dict[str, list[dict]] = {}
        for c in raw:
            for key in {c["name"].lower()} | {a.lower() for a in c["alt"]}:
                index.setdefault(key, []).append(c)
        _cities_index = index
    return _cities_index


def _load_countries() -> dict[str, str]:
    global _countries
    if _countries is None:
        with open(_DATA_DIR / "countries.json", encoding="utf-8") as f:
            _countries = json.load(f)
    return _countries


def country_display_name(code: str) -> str:
    """English country name for a 2-letter ISO code — Jooble and JSearch need a readable
    location string, not a code (Adzuna and TheirStack use the code directly)."""
    return _load_countries().get(code.upper(), code.upper())


def resolve_country(location: str) -> str | None:
    """ISO 2-letter country code for a free-text city or country name, or None if not
    recognized. Tries, in order: the code itself, an English country name, a translated
    country name, then a city/alternate-name lookup — same-named cities are disambiguated by
    population (e.g. "London" resolves to London, UK, not London, Ontario)."""
    key = location.strip().lower()
    if not key:
        return None

    countries = _load_countries()
    if len(key) == 2 and key.upper() in countries:
        return key.upper()
    for code, name in countries.items():
        if name.lower() == key:
            return code
    if key in _COUNTRY_NAME_ALIASES:
        return _COUNTRY_NAME_ALIASES[key]

    matches = _load_cities().get(key)
    if matches:
        return max(matches, key=lambda c: c["pop"])["cc"]

    return None


def resolve_countries(locations: list[str]) -> tuple[list[str], list[str]]:
    """Resolves every location to a country code. Returns (codes, unresolved): codes are the
    deduplicated ISO codes actually found; unresolved lists back the original strings that
    matched nothing, so a caller can surface them instead of silently dropping them. A
    "remote" entry isn't a place and isn't treated as an error."""
    codes: set[str] = set()
    unresolved: list[str] = []
    for loc in locations:
        if "remote" in loc.lower():
            continue
        code = resolve_country(loc)
        if code:
            codes.add(code)
        else:
            unresolved.append(loc)
    return sorted(codes), unresolved
