"""Request and response shapes. Input is validated and length-limited here."""

from datetime import datetime
from enum import StrEnum
from ipaddress import ip_address
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator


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


class Severity(StrEnum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"


class Status(StrEnum):
    new = "new"
    investigating = "investigating"
    resolved = "resolved"
    false_positive = "false_positive"


class RuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    mitre: str
    description: str


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset: Dataset
    rule_id: str
    rule_name: str
    mitre: str
    severity: Severity
    status: Status
    title: str
    description: str
    source_ip: str | None
    username: str | None
    host: str | None
    first_seen: datetime
    last_seen: datetime
    event_count: int


class AlertDetail(AlertOut):
    events: list[EventOut]
    incident_id: int | None = None


class AlertPage(BaseModel):
    total: int
    items: list[AlertOut]


class AlertUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Status


class SeverityCounts(BaseModel):
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0


class HourBucket(BaseModel):
    hour: datetime
    failed: int
    success: int


class SourceRow(BaseModel):
    source_ip: str
    failed: int
    open_alerts: int


class Overview(BaseModel):
    dataset: Dataset
    total_events: int
    open_alerts: int
    by_severity: SeverityCounts
    timeline: list[HourBucket]
    top_sources: list[SourceRow]


NonBlank = StringConstraints(strip_whitespace=True, min_length=1)


class IncidentStatus(StrEnum):
    open = "open"
    investigating = "investigating"
    contained = "contained"
    closed = "closed"


class IncidentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Annotated[str, NonBlank] = Field(max_length=200)
    alert_ids: list[int] = Field(min_length=1, max_length=50)


class IncidentAddAlert(BaseModel):
    alert_id: int


class IncidentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: IncidentStatus
    resolution: str | None = Field(default=None, max_length=4000)


class NoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body: Annotated[str, NonBlank] = Field(max_length=4000)


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    body: str
    created_at: datetime


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset: Dataset
    title: str
    severity: Severity
    status: IncidentStatus
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None


class TimelineEntry(BaseModel):
    time: datetime
    kind: str  # "alert", "note" or "system"
    text: str


class IncidentDetail(IncidentOut):
    alerts: list[AlertOut]
    timeline: list[TimelineEntry]


class NameCount(BaseModel):
    name: str
    count: int


class IpReport(BaseModel):
    ip: str
    classification: str
    total_events: int
    failed_logins: int
    successful_logins: int
    first_seen: datetime | None
    last_seen: datetime | None
    usernames: list[NameCount]
    hosts: list[str]
    alerts: list[AlertOut]
    events: list[EventOut]


class Analytics(BaseModel):
    dataset: Dataset
    total_alerts: int
    false_positive_rate: float
    closed_incidents: int
    mean_minutes_to_close: float | None
    by_rule: list[NameCount]
    by_technique: list[NameCount]
    by_status: list[NameCount]
    targeted_accounts: list[NameCount]


class SummaryOut(BaseModel):
    source: str  # "ai" or "rules"
    model: str | None
    text: str
    warnings: list[str]
