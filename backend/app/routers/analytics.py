"""Trends an analyst or lead would look at."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import Alert, Event, Incident
from ..schemas import Analytics, Dataset, NameCount

router = APIRouter(prefix="/api")


def _grouped(session: Session, column, *where, limit: int = 10) -> list[NameCount]:
    total = func.count()
    rows = session.execute(
        select(column, total).where(column.is_not(None), *where)
        .group_by(column).order_by(total.desc(), column).limit(limit)
    ).all()
    return [NameCount(name=name, count=count) for name, count in rows]


@router.get("/analytics", response_model=Analytics)
def analytics(dataset: Dataset = Dataset.demo, session: Session = Depends(get_session)):
    alerts = Alert.dataset == dataset.value
    closed = session.execute(
        select(Incident.created_at, Incident.closed_at)
        .where(Incident.dataset == dataset.value, Incident.closed_at.is_not(None))
    ).all()
    total_alerts = session.scalar(select(func.count(Alert.id)).where(alerts))
    false_positives = session.scalar(
        select(func.count(Alert.id)).where(alerts, Alert.status == "false_positive")
    )
    minutes = [(end - start).total_seconds() / 60 for start, end in closed]

    return Analytics(
        dataset=dataset,
        total_alerts=total_alerts,
        false_positive_rate=false_positives / total_alerts if total_alerts else 0.0,
        closed_incidents=len(closed),
        mean_minutes_to_close=sum(minutes) / len(minutes) if minutes else None,
        by_rule=_grouped(session, Alert.rule_name, alerts),
        by_technique=_grouped(session, Alert.mitre, alerts),
        by_status=_grouped(session, Alert.status, alerts),
        targeted_accounts=_grouped(
            session, Event.username, Event.dataset == dataset.value, Event.event_type == "login_failed"
        ),
    )
