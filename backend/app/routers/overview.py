"""Numbers for the dashboard."""

from collections import Counter
from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import Alert, Event
from ..schemas import Dataset, HourBucket, Overview, SeverityCounts, SourceRow

router = APIRouter(prefix="/api")

OPEN = ("new", "investigating")
HOURS = 24


@router.get("/overview", response_model=Overview)
def overview(dataset: Dataset = Dataset.demo, session: Session = Depends(get_session)):
    in_dataset = Event.dataset == dataset.value
    open_alerts = (Alert.dataset == dataset.value, Alert.status.in_(OPEN))

    severities = dict(session.execute(
        select(Alert.severity, func.count(Alert.id)).where(*open_alerts).group_by(Alert.severity)
    ).all())

    total_events = session.scalar(select(func.count(Event.id)).where(in_dataset))

    # The 24 hours ending at the newest event, so older uploaded logs still chart.
    timeline: list[HourBucket] = []
    latest = session.scalar(
        select(Event.timestamp).where(in_dataset).order_by(Event.timestamp.desc()).limit(1)
    )
    if latest is not None:
        end = latest.replace(minute=0, second=0, microsecond=0)
        start = end - timedelta(hours=HOURS - 1)
        failed, succeeded = Counter(), Counter()
        rows = session.execute(
            select(Event.timestamp, Event.event_type).where(in_dataset, Event.timestamp >= start)
        )
        for when, kind in rows:
            hour = when.replace(minute=0, second=0, microsecond=0)
            if kind == "login_failed":
                failed[hour] += 1
            elif kind == "login_success":
                succeeded[hour] += 1
        for offset in range(HOURS):
            hour = start + timedelta(hours=offset)
            timeline.append(HourBucket(hour=hour, failed=failed[hour], success=succeeded[hour]))

    top = session.execute(
        select(Event.source_ip, func.count(Event.id).label("failed"))
        .where(in_dataset, Event.event_type == "login_failed", Event.source_ip.is_not(None))
        .group_by(Event.source_ip)
        .order_by(func.count(Event.id).desc(), Event.source_ip)
        .limit(5)
    ).all()
    alerts_by_ip = dict(session.execute(
        select(Alert.source_ip, func.count(Alert.id)).where(*open_alerts).group_by(Alert.source_ip)
    ).all())

    return Overview(
        dataset=dataset,
        total_events=total_events,
        open_alerts=sum(severities.values()),
        by_severity=SeverityCounts(**severities),
        timeline=timeline,
        top_sources=[SourceRow(source_ip=ip, failed=n, open_alerts=alerts_by_ip.get(ip, 0)) for ip, n in top],
    )
