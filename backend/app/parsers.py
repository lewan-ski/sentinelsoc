"""Parser for OpenSSH and sudo lines from a Linux auth.log."""

import re
from datetime import datetime, timedelta, timezone
from ipaddress import ip_address

from .schemas import EventIn, EventType

# Both syslog ("Dec 23 10:15:01") and ISO 8601 timestamps are common.
_PREFIX = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2}T\S+|[A-Z][a-z]{2}\s+\d{1,2}\s\d{2}:\d{2}:\d{2})\s+"
    r"(?P<host>\S+)\s+(?P<proc>[\w\-]+)(?:\[\d+\])?:\s+(?P<body>.*)$"
)
_FAILED = re.compile(r"^Failed \S+ for (?:invalid user )?(?P<user>\S+) from (?P<ip>\S+) port \d+")
_ACCEPTED = re.compile(r"^Accepted \S+ for (?P<user>\S+) from (?P<ip>\S+) port \d+")
_SUDO = re.compile(r"^\s*(?P<user>\S+) : .*COMMAND=(?P<cmd>.+)$")


def _parse_time(raw: str, now: datetime) -> datetime:
    if raw[0].isdigit():
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    # Syslog has no year: assume the current one, or last year if that lands in the future.
    parsed = datetime.strptime(f"{now.year} {raw}", "%Y %b %d %H:%M:%S").replace(tzinfo=timezone.utc)
    if parsed > now + timedelta(days=1):
        parsed = parsed.replace(year=now.year - 1)
    return parsed


def parse_auth_line(line: str, now: datetime | None = None) -> EventIn | None:
    """Return an event, or None for lines this parser does not understand."""
    now = now or datetime.now(timezone.utc)
    match = _PREFIX.match(line.strip())
    if not match:
        return None
    body = match["body"]
    proc = match["proc"]

    username = source_ip = None
    if proc.startswith("sshd") and (found := _FAILED.match(body)):
        event_type = EventType.login_failed
        username, source_ip = found["user"], found["ip"]
    elif proc.startswith("sshd") and (found := _ACCEPTED.match(body)):
        event_type = EventType.login_success
        username, source_ip = found["user"], found["ip"]
    elif proc == "sudo" and (found := _SUDO.match(body)):
        event_type = EventType.privilege_escalation
        username = found["user"]
    else:
        return None

    try:
        if source_ip is not None:
            source_ip = str(ip_address(source_ip))
        timestamp = _parse_time(match["ts"], now)
    except ValueError:
        return None

    return EventIn(
        timestamp=timestamp,
        source="auth.log",
        event_type=event_type,
        username=username[:128],
        source_ip=source_ip,
        host=match["host"][:128],
        message=body[:2000],
    )
