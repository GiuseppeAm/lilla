from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.db import init_db
from app.routers import profile, schedule, sourcing, usage


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="LillA", version="0.1.0", lifespan=lifespan)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "app": "LillA", "env": settings.app_env}


app.include_router(profile.router, prefix="/api", tags=["profile"])
app.include_router(usage.router, prefix="/api", tags=["usage"])
app.include_router(schedule.router, prefix="/api", tags=["schedule"])
app.include_router(sourcing.router, prefix="/api", tags=["sourcing"])

# Serve the built frontend at / (after API routes, so they take priority).
# In dev, run the Vite dev server instead (it proxies /api to this server).
_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if _dist.exists():
    app.mount("/", StaticFiles(directory=str(_dist), html=True), name="frontend")
