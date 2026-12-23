"""Summaries are made only when an analyst asks."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..ai import summarise
from ..db import get_session
from ..models import Alert, AlertEvent, Event
from ..schemas import SummaryOut
from .incidents import get_incident, linked_alerts

router = APIRouter(prefix="/api")


def _evidence_events(session: Session, alerts: list[Alert]) -> list[Event]:
    ids = select(AlertEvent.event_id).where(AlertEvent.alert_id.in_([a.id for a in alerts]))
    return session.scalars(select(Event).where(Event.id.in_(ids)).order_by(Event.timestamp, Event.id)).all()


@router.post("/alerts/{alert_id}/summary", response_model=SummaryOut)
def summarise_alert(alert_id: int, session: Session = Depends(get_session)):
    alert = session.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(404, "Alert not found.")
    return summarise(alert.dataset, [alert], _evidence_events(session, [alert]))


@router.post("/incidents/{incident_id}/summary", response_model=SummaryOut)
def summarise_incident(incident_id: int, session: Session = Depends(get_session)):
    incident = get_incident(session, incident_id)
    alerts = linked_alerts(session, incident.id)
    return summarise(incident.dataset, alerts, _evidence_events(session, alerts))
