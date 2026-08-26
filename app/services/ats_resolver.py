"""Resolve a target company's career-page URL to an ATS provider + board token, so its
postings can be pulled from that ATS's public per-company board API instead of scraping the
career page itself (see PROJECT.md → Sourcing research → Target-company career pages).

Two tiers, cheapest first:
1. The URL itself already IS the ATS's job-board URL (`jobs.lever.co/acme`,
   `boards.greenhouse.io/acme`, ...) — the common case, no network call needed.
2. A custom domain (`careers.acme.com`) that's a storefront embedding one of the same
   platforms — one one-time fetch of the page to find the embedded platform's signature
   (e.g. an iframe/script src pointing at `boards.greenhouse.io/...`), not a scrape of job
   listings themselves.

Returns (None, None) when no supported ATS is detected, rather than guessing — the caller is
expected to surface that honestly ("direct feed unavailable") rather than fall back to scraping.
"""

import re

import httpx

# (provider name, pattern with the token as the sole capture group)
_URL_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("greenhouse", re.compile(r"(?:job-boards|boards)\.greenhouse\.io/([a-zA-Z0-9_-]+)")),
    ("lever", re.compile(r"jobs\.lever\.co/([a-zA-Z0-9_-]+)")),
    ("ashby", re.compile(r"jobs\.ashbyhq\.com/([a-zA-Z0-9_-]+)")),
    ("workable", re.compile(r"apply\.workable\.com/([a-zA-Z0-9_-]+)")),
    ("smartrecruiters", re.compile(r"jobs\.smartrecruiters\.com/([a-zA-Z0-9_-]+)")),
    ("recruitee", re.compile(r"([a-zA-Z0-9_-]+)\.recruitee\.com")),
]


def _match_patterns(text: str) -> tuple[str, str] | None:
    for provider, pattern in _URL_PATTERNS:
        m = pattern.search(text)
        if m:
            return provider, m.group(1)
    return None


def resolve_ats(url: str) -> tuple[str | None, str | None]:
    """Best-effort. Never raises — a failed/slow fetch just means "unsupported"."""
    if not url:
        return None, None

    direct = _match_patterns(url)
    if direct:
        return direct

    try:
        response = httpx.get(url, timeout=10, follow_redirects=True)
        response.raise_for_status()
    except Exception:
        return None, None

    # Check the final URL first — a plain domain redirect straight to the ATS is common and
    # doesn't require finding anything in the page body at all.
    found = _match_patterns(str(response.url)) or _match_patterns(response.text)
    return found if found else (None, None)


def resolve_target_companies(companies: list, previous: list[dict]) -> None:
    """Mutates `companies` (list of `TargetCompany`) in place, filling in `ats_provider`/
    `board_token`. Only re-resolves a company whose URL isn't already resolved from `previous`
    (the prior save's stored `target_companies`), so editing one company on save doesn't refetch
    every other company's career page."""
    resolved_by_url = {
        p["url"]: (p.get("ats_provider"), p.get("board_token"))
        for p in previous
        if p.get("url") and p.get("ats_provider")
    }
    for co in companies:
        if co.url in resolved_by_url:
            co.ats_provider, co.board_token = resolved_by_url[co.url]
            continue
        co.ats_provider, co.board_token = resolve_ats(co.url)
