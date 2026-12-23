"""Storing events. The dataset is always chosen by the server."""

from sqlalchemy.orm import Session

from .models import Event
from .schemas import Dataset, EventIn


def store_events(session: Session, events: list[EventIn], dataset: Dataset) -> int:
    session.add_all(
        Event(dataset=dataset.value, **{**e.model_dump(), "event_type": e.event_type.value})
        for e in events
    )
    session.commit()
    return len(events)
