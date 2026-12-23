"""Application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from . import db, models  # noqa: F401  (models registers the tables)
from .routers import alerts, analytics, events, incidents, ips, overview, summaries


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.Base.metadata.create_all(db.engine)
    yield


app = FastAPI(title="SentinelSOC API", version="1.0.0", lifespan=lifespan)


@app.middleware("http")
async def block_cross_site_writes(request: Request, call_next):
    # There is no login, so stop other websites from changing data through the analyst's browser.
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get("sec-fetch-site") == "cross-site":
        return JSONResponse({"detail": "Cross-site requests are not allowed."}, status_code=403)
    return await call_next(request)


app.include_router(events.router)
app.include_router(alerts.router)
app.include_router(overview.router)
app.include_router(incidents.router)
app.include_router(ips.router)
app.include_router(analytics.router)
app.include_router(summaries.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
