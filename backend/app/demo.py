"""Synthetic demo events.

Nothing here comes from a real system. IP addresses are taken from the ranges
RFC 5737 reserves for documentation, and every username and host is invented.
"""

import random
from datetime import datetime, timedelta, timezone

from .schemas import EventIn, EventType

USERS = ["a.tan", "s.kumar", "n.aziz", "j.lim", "m.wong", "r.devi"]
HOSTS = ["demo-web-01", "demo-db-01", "demo-vpn-01"]
OFFICE_IPS = [f"192.0.2.{n}" for n in range(10, 30)]


def _event(when, event_type, user, ip, host, note) -> EventIn:
    return EventIn(
        timestamp=when,
        source="demo",
        event_type=event_type,
        username=user,
        source_ip=ip,
        host=host,
        message=f"[SYNTHETIC] {note}",
    )


def generate(now: datetime | None = None, seed: int = 7) -> list[EventIn]:
    """Build about 24 hours of normal activity with a few attack-like patterns."""
    now = (now or datetime.now(timezone.utc)).replace(microsecond=0)
    rng = random.Random(seed)
    events: list[EventIn] = []

    # Normal logins, with the occasional mistyped password.
    for _ in range(220):
        when = now - timedelta(seconds=rng.randint(600, 24 * 3600))
        user, ip, host = rng.choice(USERS), rng.choice(OFFICE_IPS), rng.choice(HOSTS)
        if rng.random() < 0.06:
            events.append(_event(when, EventType.login_failed, user, ip, host, "Mistyped password"))
            when += timedelta(seconds=20)
        events.append(_event(when, EventType.login_success, user, ip, host, "Login accepted"))

    # Pattern 1: many failures for one account from one address (brute force).
    start = now - timedelta(hours=5)
    for i in range(40):
        events.append(_event(start + timedelta(seconds=i * 6), EventType.login_failed,
                             "admin", "203.0.113.45", "demo-web-01", "Password rejected"))

    # Pattern 2: one address trying many accounts (password spraying).
    start = now - timedelta(hours=3)
    for i, user in enumerate(USERS + ["backup", "test", "oracle", "guest"]):
        events.append(_event(start + timedelta(seconds=i * 25), EventType.login_failed,
                             user, "198.51.100.23", "demo-vpn-01", "Password rejected"))

    # Pattern 3: failures followed by a success and privilege use (possible compromise).
    start = now - timedelta(hours=1)
    for i in range(9):
        events.append(_event(start + timedelta(seconds=i * 8), EventType.login_failed,
                             "r.devi", "203.0.113.99", "demo-db-01", "Password rejected"))
    events.append(_event(start + timedelta(seconds=90), EventType.login_success,
                         "r.devi", "203.0.113.99", "demo-db-01", "Login accepted"))
    events.append(_event(start + timedelta(seconds=150), EventType.privilege_escalation,
                         "r.devi", "203.0.113.99", "demo-db-01", "sudo used"))

    return sorted(events, key=lambda e: e.timestamp)
