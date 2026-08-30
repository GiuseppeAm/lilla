from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.auth import BasicAuthMiddleware
from app.config import settings
from app.db import init_db
from app.routers import (
    application_prep,
    notify,
    profile,
    schedule,
    scoring,
    search_profile,
    sourcing,
    usage,
)
from app.services.scheduler import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(title="LillA", version="0.1.0", lifespan=lifespan)
app.add_middleware(BasicAuthMiddleware)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "app": "LillA", "env": settings.app_env}


app.include_router(profile.router, prefix="/api", tags=["profile"])
app.include_router(usage.router, prefix="/api", tags=["usage"])
app.include_router(schedule.router, prefix="/api", tags=["schedule"])
app.include_router(sourcing.router, prefix="/api", tags=["sourcing"])
app.include_router(scoring.router, prefix="/api", tags=["scoring"])
app.include_router(notify.router, prefix="/api", tags=["notify"])
app.include_router(search_profile.router, prefix="/api", tags=["search-profile"])
app.include_router(application_prep.router, prefix="/api", tags=["application"])

# Serve the built frontend at / (after API routes, so they take priority).
# In dev, run the Vite dev server instead (it proxies /api to this server).
_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if _dist.exists():
    app.mount("/", StaticFiles(directory=str(_dist), html=True), name="frontend")
