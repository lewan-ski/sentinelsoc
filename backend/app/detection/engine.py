"""Runs the rules on one dataset and stores the results as alerts."""

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..models import Alert, AlertEvent, Event
from ..schemas import Dataset
from .rules import run_rules

# Upper bound on how many of the newest authentication events one run looks at.
MAX_EVENTS = 50_000
RELEVANT = ("login_failed", "login_success", "privilege_escalation")


def run_detection(session: Session, dataset: Dataset) -> int:
    """Create or update alerts for a dataset and return how many are new.

    An analyst's status is never overwritten.
    """
    events = session.scalars(
        select(Event)
        .where(Event.dataset == dataset.value, Event.event_type.in_(RELEVANT))
        .order_by(Event.timestamp.desc(), Event.id.desc())
        .limit(MAX_EVENTS)
    ).all()
    existing = {a.key: a for a in session.scalars(select(Alert).where(Alert.dataset == dataset.value))}

    created = 0
    for finding in run_rules(events):
        alert = existing.get(finding.key)
        if alert is None:
            alert = Alert(dataset=dataset.value, key=finding.key, status="new")
            session.add(alert)
            created += 1
        alert.rule_id = finding.rule.id
        alert.rule_name = finding.rule.name
        alert.mitre = finding.rule.mitre
        alert.severity = finding.severity
        alert.title = finding.title
        alert.description = finding.description
        alert.source_ip = finding.source_ip
        alert.username = finding.username
        alert.host = finding.host
        alert.first_seen = finding.first_seen
        alert.last_seen = finding.last_seen
        alert.event_count = len(finding.event_ids)
        session.flush()
        session.execute(delete(AlertEvent).where(AlertEvent.alert_id == alert.id))
        session.add_all(AlertEvent(alert_id=alert.id, event_id=i) for i in finding.event_ids)

    session.commit()
    return created
