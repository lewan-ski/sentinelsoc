"""Detection rules as plain functions: events in, findings out. No database access.

Events only need: id, timestamp, event_type, username, source_ip, host.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta

WINDOW = timedelta(minutes=10)
REPEATED_THRESHOLD = 5    # failures for one account from one address
BRUTE_FORCE_THRESHOLD = 20
SPRAY_THRESHOLD = 5       # different accounts from one address
PRIVILEGE_WINDOW = timedelta(minutes=30)


@dataclass(frozen=True)
class Rule:
    id: str
    name: str
    mitre: str
    description: str


REPEATED = Rule("SSOC-001", "Repeated failed logins", "T1110.001",
                f"{REPEATED_THRESHOLD} or more failures for one account from one address in 10 minutes.")
BRUTE_FORCE = Rule("SSOC-002", "Brute-force attempt", "T1110.001",
                   f"{BRUTE_FORCE_THRESHOLD} or more failures for one account from one address in 10 minutes.")
SPRAYING = Rule("SSOC-003", "Password spraying", "T1110.003",
                f"One address failing against {SPRAY_THRESHOLD} or more accounts in 10 minutes.")
COMPROMISE = Rule("SSOC-004", "Successful login after repeated failures", "T1078",
                  f"A success that follows {REPEATED_THRESHOLD} or more failures from the same address.")
PRIVILEGE = Rule("SSOC-005", "Privilege use after suspicious login", "T1548.003",
                 "Privilege escalation by an account within 30 minutes of a suspicious login.")

RULES = [REPEATED, BRUTE_FORCE, SPRAYING, COMPROMISE, PRIVILEGE]


@dataclass
class Finding:
    key: str  # stable identity, so re-running detection updates instead of duplicating
    rule: Rule
    severity: str
    title: str
    description: str
    source_ip: str | None
    username: str | None
    host: str | None
    first_seen: datetime
    last_seen: datetime
    event_ids: list[int]


def _ordered(events):
    return sorted(events, key=lambda e: (e.timestamp, e.id))


def _bursts(events):
    """Split time-ordered events wherever the gap is longer than the window."""
    burst = []
    for event in events:
        if burst and event.timestamp - burst[-1].timestamp > WINDOW:
            yield burst
            burst = []
        burst.append(event)
    if burst:
        yield burst


def _peak(burst, measure) -> int:
    """Highest value of measure() over any window inside the burst."""
    best = start = 0
    for end, event in enumerate(burst):
        while event.timestamp - burst[start].timestamp > WINDOW:
            start += 1
        best = max(best, measure(burst[start:end + 1]))
    return best


def _common(values):
    unique = set(values)
    return unique.pop() if len(unique) == 1 else None


def _finding(rule, severity, key, events, title, description, source_ip, username) -> Finding:
    return Finding(
        key=key, rule=rule, severity=severity, title=title, description=description,
        source_ip=source_ip, username=username, host=_common(e.host for e in events),
        first_seen=events[0].timestamp, last_seen=events[-1].timestamp,
        event_ids=[e.id for e in events],
    )


def failed_login_findings(events) -> list[Finding]:
    """SSOC-001 and SSOC-002. One finding per burst, escalating with volume."""
    groups = defaultdict(list)
    for e in _ordered(events):
        if e.event_type == "login_failed" and e.source_ip and e.username:
            groups[(e.source_ip, e.username)].append(e)

    findings = []
    for (ip, user), failures in groups.items():
        for burst in _bursts(failures):
            peak = _peak(burst, len)
            if peak < REPEATED_THRESHOLD:
                continue
            rule, severity = (BRUTE_FORCE, "high") if peak >= BRUTE_FORCE_THRESHOLD else (REPEATED, "medium")
            findings.append(_finding(
                rule, severity, f"guessing|{ip}|{user}|{burst[0].timestamp.isoformat()}", burst,
                f"{rule.name} on '{user}' from {ip}",
                f"{len(burst)} failed logins, up to {peak} within 10 minutes.", ip, user))
    return findings


def spraying_findings(events) -> list[Finding]:
    groups = defaultdict(list)
    for e in _ordered(events):
        if e.event_type == "login_failed" and e.source_ip and e.username:
            groups[e.source_ip].append(e)

    findings = []
    for ip, failures in groups.items():
        for burst in _bursts(failures):
            accounts = lambda items: len({e.username for e in items})
            if _peak(burst, accounts) < SPRAY_THRESHOLD:
                continue
            findings.append(_finding(
                SPRAYING, "high", f"spray|{ip}|{burst[0].timestamp.isoformat()}", burst,
                f"Password spraying from {ip}",
                f"{len(burst)} failed logins across {accounts(burst)} accounts.", ip, None))
    return findings


def compromise_findings(events) -> list[Finding]:
    """SSOC-004, plus SSOC-005 for privilege use that follows it."""
    ordered = _ordered(events)
    failures = defaultdict(list)
    findings = []
    suspicious = []  # (success event, finding)

    for e in ordered:
        pair = (e.source_ip, e.username)
        if not (e.source_ip and e.username):
            continue
        if e.event_type == "login_failed":
            failures[pair].append(e)
        elif e.event_type == "login_success":
            recent = [f for f in failures[pair] if e.timestamp - f.timestamp <= WINDOW]
            failures[pair] = []  # a success ends the run of failures
            if len(recent) < REPEATED_THRESHOLD:
                continue
            finding = _finding(
                COMPROMISE, "critical", f"compromise|{pair[0]}|{pair[1]}|{e.timestamp.isoformat()}",
                recent + [e], f"Possible account compromise: '{e.username}' from {e.source_ip}",
                f"Login succeeded after {len(recent)} failures from the same address.",
                e.source_ip, e.username)
            findings.append(finding)
            suspicious.append((e, finding))

    for success, _ in suspicious:
        used = [
            e for e in ordered
            if e.event_type == "privilege_escalation" and e.username == success.username
            and e.host == success.host
            and timedelta(0) <= e.timestamp - success.timestamp <= PRIVILEGE_WINDOW
        ]
        if used:
            findings.append(_finding(
                PRIVILEGE, "critical",
                f"privilege|{success.source_ip}|{success.username}|{success.timestamp.isoformat()}",
                [success] + used, f"Privilege use by '{success.username}' after a suspicious login",
                f"{len(used)} privileged command(s) within 30 minutes of the login.",
                success.source_ip, success.username))
    return findings


def run_rules(events) -> list[Finding]:
    events = list(events)
    return failed_login_findings(events) + spraying_findings(events) + compromise_findings(events)
