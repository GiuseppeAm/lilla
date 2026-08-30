"""Phase 7 — shared-password gate for every route once LillA is reachable beyond localhost.

Disabled by construction when `LILLAI_API_KEY` isn't set, so local dev (no key in `.env`) is
unaffected — this only activates once a real deployment sets the env var. Single shared
password, not per-user accounts: matches the single-user scale of the whole app, per PROJECT.md's
Deployment research (no third-party auth provider, no new local installs).

HTTP Basic rather than a custom header: browsers handle the login prompt natively (the frontend
needs zero code for it), and it protects the static SPA files too, not just `/api/*` — a bearer
token in a request header wouldn't gate the HTML/JS the SPA itself ships.
"""

import hmac

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.config import settings

# Railway (or any platform) health/uptime checks shouldn't need credentials.
_EXEMPT_PATHS = {"/api/health"}


def _credentials_match(username: str, password: str) -> bool:
    # Constant-time compare on both fields: a shared secret is exactly the kind of value a
    # timing side-channel could otherwise leak a character at a time.
    user_ok = hmac.compare_digest(username, settings.lillai_username)
    pass_ok = hmac.compare_digest(password, settings.lillai_api_key or "")
    return user_ok and pass_ok


class BasicAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if not settings.lillai_api_key or request.url.path in _EXEMPT_PATHS:
            return await call_next(request)

        header = request.headers.get("authorization", "")
        if header.startswith("Basic "):
            try:
                import base64

                decoded = base64.b64decode(header[6:]).decode("utf-8")
                username, _, password = decoded.partition(":")
            except Exception:
                username, password = "", ""
            if _credentials_match(username, password):
                return await call_next(request)

        return Response(
            status_code=401,
            headers={"WWW-Authenticate": 'Basic realm="LillA"'},
        )
