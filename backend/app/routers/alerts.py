"""Alerts and the rules behind them."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from ..db import get_session
from ..detection.rules import RULES
from ..models import Alert, AlertEvent, Event, IncidentAlert
from ..schemas import AlertDetail, AlertOut, AlertPage, AlertUpdate, Dataset, RuleOut, Severity, Status

router = APIRouter(prefix="/api")

SEVERITY_RANK = case({"critical": 0, "high": 1, "medium": 2, "low": 3}, value=Alert.severity, else_=4)


@router.get("/rules", response_model=list[RuleOut])
def list_rules():
    return RULES


@router.get("/alerts", response_model=AlertPage)
def list_alerts(
    dataset: Dataset = Dataset.demo,
    severity: Severity | None = None,
    status: Status | None = None,
    source_ip: str | None = Query(default=None, max_length=45),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
):
    where = [Alert.dataset == dataset.value]
    if severity:
        where.append(Alert.severity == severity.value)
    if status:
        where.append(Alert.status == status.value)
    if source_ip:
        where.append(Alert.source_ip == source_ip)
    total = session.scalar(select(func.count(Alert.id)).where(*where))
    items = session.scalars(
        select(Alert).where(*where)
        .order_by(SEVERITY_RANK, Alert.last_seen.desc(), Alert.id.desc())
        .limit(limit).offset(offset)
    ).all()
    return AlertPage(total=total, items=items)


def _get(session: Session, alert_id: int) -> Alert:
    alert = session.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(404, "Alert not found.")
    return alert


@router.get("/alerts/{alert_id}", response_model=AlertDetail)
def get_alert(alert_id: int, session: Session = Depends(get_session)):
    alert = _get(session, alert_id)
    events = session.scalars(
        select(Event).join(AlertEvent, AlertEvent.event_id == Event.id)
        .where(AlertEvent.alert_id == alert.id)
        .order_by(Event.timestamp, Event.id)
    ).all()
    incident_id = session.scalar(select(IncidentAlert.incident_id).where(IncidentAlert.alert_id == alert.id))
    return AlertDetail(**AlertOut.model_validate(alert).model_dump(), events=events, incident_id=incident_id)


@router.patch("/alerts/{alert_id}", response_model=AlertOut)
def update_alert(alert_id: int, update: AlertUpdate, session: Session = Depends(get_session)):
    alert = _get(session, alert_id)
    alert.status = update.status.value
    session.commit()
    return alert
