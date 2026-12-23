"""Incidents: group alerts, track status, keep notes and a timeline."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import Alert, Incident, IncidentAlert, IncidentNote, utcnow
from ..schemas import (
    AlertOut,
    Dataset,
    IncidentAddAlert,
    IncidentCreate,
    IncidentDetail,
    IncidentOut,
    IncidentStatus,
    IncidentUpdate,
    NoteCreate,
    NoteOut,
    TimelineEntry,
)

router = APIRouter(prefix="/api/incidents")

RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def get_incident(session: Session, incident_id: int) -> Incident:
    incident = session.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(404, "Incident not found.")
    return incident


def linked_alerts(session: Session, incident_id: int) -> list[Alert]:
    return session.scalars(
        select(Alert).join(IncidentAlert, IncidentAlert.alert_id == Alert.id)
        .where(IncidentAlert.incident_id == incident_id)
        .order_by(Alert.first_seen, Alert.id)
    ).all()


def add_note(session: Session, incident: Incident, body: str, kind: str = "note") -> IncidentNote:
    note = IncidentNote(incident_id=incident.id, kind=kind, body=body)
    session.add(note)
    incident.updated_at = utcnow()
    return note


def _link(session: Session, incident: Incident, alert_id: int) -> Alert:
    alert = session.get(Alert, alert_id)
    if alert is None or alert.dataset != incident.dataset:
        raise HTTPException(422, f"Alert {alert_id} is not in the {incident.dataset} dataset.")
    taken = session.scalar(select(IncidentAlert.incident_id).where(IncidentAlert.alert_id == alert_id))
    if taken is not None:
        raise HTTPException(409, f"Alert {alert_id} already belongs to incident {taken}.")
    session.add(IncidentAlert(incident_id=incident.id, alert_id=alert_id))
    if alert.status == "new":
        alert.status = "investigating"
    if RANK[alert.severity] > RANK[incident.severity]:
        incident.severity = alert.severity
    add_note(session, incident, f"Alert linked: {alert.title}", "system")
    session.flush()
    return alert


def _detail(session: Session, incident: Incident) -> IncidentDetail:
    alerts = linked_alerts(session, incident.id)
    notes = session.scalars(
        select(IncidentNote).where(IncidentNote.incident_id == incident.id)
        .order_by(IncidentNote.created_at, IncidentNote.id)
    ).all()
    # What happened (alert activity) and what the analyst did (notes), in one time order.
    timeline = [TimelineEntry(time=a.first_seen, kind="alert", text=a.title) for a in alerts]
    timeline += [TimelineEntry(time=n.created_at, kind=n.kind, text=n.body) for n in notes]
    timeline.sort(key=lambda entry: entry.time)
    return IncidentDetail(
        **IncidentOut.model_validate(incident).model_dump(),
        alerts=[AlertOut.model_validate(a) for a in alerts],
        timeline=timeline,
    )


@router.get("", response_model=list[IncidentOut])
def list_incidents(dataset: Dataset = Dataset.demo, session: Session = Depends(get_session)):
    return session.scalars(
        select(Incident).where(Incident.dataset == dataset.value)
        .order_by((Incident.status == "closed"), Incident.updated_at.desc(), Incident.id.desc())
        .limit(200)
    ).all()


@router.post("", response_model=IncidentDetail, status_code=201)
def create_incident(body: IncidentCreate, session: Session = Depends(get_session)):
    first = session.get(Alert, body.alert_ids[0])
    if first is None:
        raise HTTPException(422, f"Alert {body.alert_ids[0]} does not exist.")
    incident = Incident(dataset=first.dataset, title=body.title, severity=first.severity, status="open")
    session.add(incident)
    session.flush()
    for alert_id in dict.fromkeys(body.alert_ids):
        _link(session, incident, alert_id)
    session.commit()
    return _detail(session, incident)


@router.get("/{incident_id}", response_model=IncidentDetail)
def read_incident(incident_id: int, session: Session = Depends(get_session)):
    return _detail(session, get_incident(session, incident_id))


@router.post("/{incident_id}/alerts", response_model=IncidentDetail)
def add_alert(incident_id: int, body: IncidentAddAlert, session: Session = Depends(get_session)):
    incident = get_incident(session, incident_id)
    if incident.status == "closed":
        raise HTTPException(409, "Reopen the incident before adding alerts.")
    _link(session, incident, body.alert_id)
    session.commit()
    return _detail(session, incident)


@router.post("/{incident_id}/notes", response_model=NoteOut, status_code=201)
def create_note(incident_id: int, body: NoteCreate, session: Session = Depends(get_session)):
    incident = get_incident(session, incident_id)
    note = add_note(session, incident, body.body)
    session.commit()
    return note


@router.patch("/{incident_id}", response_model=IncidentDetail)
def update_incident(incident_id: int, body: IncidentUpdate, session: Session = Depends(get_session)):
    incident = get_incident(session, incident_id)
    new = body.status.value
    if new != incident.status:
        if body.status is IncidentStatus.closed:
            if not (body.resolution or "").strip():
                raise HTTPException(422, "Say how the incident was resolved before closing it.")
            add_note(session, incident, f"Resolution: {body.resolution.strip()}")
            incident.closed_at = utcnow()
            for alert in linked_alerts(session, incident.id):
                if alert.status != "false_positive":
                    alert.status = "resolved"
        else:
            incident.closed_at = None
        add_note(session, incident, f"Status changed from {incident.status} to {new}.", "system")
        incident.status = new
        session.commit()
    return _detail(session, incident)
