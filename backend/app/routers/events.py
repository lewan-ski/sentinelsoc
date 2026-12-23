"""Event ingestion, listing and demo data."""

import secrets

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_session
from ..demo import generate
from ..ingest import store_events
from ..models import Alert, AlertEvent, Event, Incident, IncidentAlert, IncidentNote
from ..parsers import parse_auth_line
from ..schemas import Dataset, EventBatch, EventPage, EventType, IngestResult, Summary

router = APIRouter(prefix="/api")

MAX_LOG_BYTES = 1_000_000


def require_ingest_key(x_api_key: str | None = Header(default=None)) -> None:
    expected = get_settings().ingest_api_key
    if expected is None:
        raise HTTPException(503, "Live ingestion is disabled. Set INGEST_API_KEY to enable it.")
    if x_api_key is None or not secrets.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(401, "Missing or wrong X-API-Key header.")


@router.post("/events", response_model=IngestResult, status_code=201,
             dependencies=[Depends(require_ingest_key)])
def ingest_events(batch: EventBatch, session: Session = Depends(get_session)):
    accepted = store_events(session, batch.events, Dataset.live)
    return IngestResult(dataset=Dataset.live, accepted=accepted)


@router.post("/events/auth-log", response_model=IngestResult, status_code=201,
             dependencies=[Depends(require_ingest_key)])
def ingest_auth_log(
    text: str = Body(media_type="text/plain"),
    session: Session = Depends(get_session),
):
    if len(text.encode()) > MAX_LOG_BYTES:
        raise HTTPException(413, "Send at most 1 MB per request.")
    lines = [line for line in text.splitlines() if line.strip()]
    events = [event for line in lines if (event := parse_auth_line(line))]
    if events:
        store_events(session, events, Dataset.live)
    return IngestResult(dataset=Dataset.live, accepted=len(events), skipped=len(lines) - len(events))


@router.post("/demo/reset", response_model=IngestResult)
def reset_demo(session: Session = Depends(get_session)):
    """Replace the demo dataset with fresh synthetic events. Live data is untouched."""
    demo = Dataset.demo.value
    demo_alerts = select(Alert.id).where(Alert.dataset == demo)
    demo_incidents = select(Incident.id).where(Incident.dataset == demo)
    session.execute(delete(IncidentNote).where(IncidentNote.incident_id.in_(demo_incidents)))
    session.execute(delete(IncidentAlert).where(IncidentAlert.incident_id.in_(demo_incidents)))
    session.execute(delete(Incident).where(Incident.dataset == demo))
    session.execute(delete(AlertEvent).where(AlertEvent.alert_id.in_(demo_alerts)))
    session.execute(delete(Alert).where(Alert.dataset == demo))
    session.execute(delete(Event).where(Event.dataset == demo))
    accepted = store_events(session, generate(), Dataset.demo)
    return IngestResult(dataset=Dataset.demo, accepted=accepted)


@router.get("/events", response_model=EventPage)
def list_events(
    dataset: Dataset = Dataset.demo,
    event_type: EventType | None = None,
    search: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
):
    where = [Event.dataset == dataset.value]
    if event_type:
        where.append(Event.event_type == event_type.value)
    if search:
        where.append(or_(
            Event.username.icontains(search, autoescape=True),
            Event.source_ip.icontains(search, autoescape=True),
            Event.host.icontains(search, autoescape=True),
        ))
    total = session.scalar(select(func.count(Event.id)).where(*where))
    items = session.scalars(
        select(Event).where(*where).order_by(Event.timestamp.desc(), Event.id.desc())
        .limit(limit).offset(offset)
    ).all()
    return EventPage(total=total, items=items)


@router.get("/summary", response_model=Summary)
def summary(dataset: Dataset = Dataset.demo, session: Session = Depends(get_session)):
    def count(column, *extra):
        return session.scalar(select(func.count(column)).where(Event.dataset == dataset.value, *extra))

    return Summary(
        dataset=dataset,
        total_events=count(Event.id),
        failed_logins=count(Event.id, Event.event_type == EventType.login_failed.value),
        successful_logins=count(Event.id, Event.event_type == EventType.login_success.value),
        unique_source_ips=count(func.distinct(Event.source_ip)),
    )
