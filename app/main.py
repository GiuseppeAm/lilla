from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.db import init_db
from app.routers import profile


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="LillAI", version="0.1.0", lifespan=lifespan)
app.include_router(profile.router, tags=["profile"])


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "app": "LillAI", "env": settings.app_env}
