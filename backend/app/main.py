"""Application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import db, models  # noqa: F401  (models registers the tables)
from .routers import events


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.Base.metadata.create_all(db.engine)
    yield


app = FastAPI(title="SentinelSOC API", version="0.1.0", lifespan=lifespan)
app.include_router(events.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
