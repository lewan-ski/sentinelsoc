"""Request and response shapes. Input is validated and length-limited here."""

from datetime import datetime
from enum import StrEnum
from ipaddress import ip_address

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Dataset(StrEnum):
    demo = "demo"
    live = "live"


class EventType(StrEnum):
    login_success = "login_success"
    login_failed = "login_failed"
    logout = "logout"
    privilege_escalation = "privilege_escalation"
    other = "other"


class EventIn(BaseModel):
    # Unknown fields are rejected, so a client cannot choose the dataset.
    model_config = ConfigDict(extra="forbid")

    timestamp: datetime
    source: str = Field(default="api", max_length=32)
    event_type: EventType
    username: str | None = Field(default=None, max_length=128)
    source_ip: str | None = None
    host: str | None = Field(default=None, max_length=128)
    message: str = Field(default="", max_length=2000)

    @field_validator("source_ip")
    @classmethod
    def valid_ip(cls, value: str | None) -> str | None:
        return None if value in (None, "") else str(ip_address(value))


class EventBatch(BaseModel):
    events: list[EventIn] = Field(min_length=1, max_length=1000)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset: Dataset
    timestamp: datetime
    source: str
    event_type: str
    username: str | None
    source_ip: str | None
    host: str | None
    message: str


class EventPage(BaseModel):
    total: int
    items: list[EventOut]


class IngestResult(BaseModel):
    dataset: Dataset
    accepted: int
    skipped: int = 0


class Summary(BaseModel):
    dataset: Dataset
    total_events: int
    failed_logins: int
    successful_logins: int
    unique_source_ips: int
