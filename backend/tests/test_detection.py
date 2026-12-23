from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app.detection.rules import run_rules

START = datetime(2026, 12, 23, 9, 0, tzinfo=timezone.utc)


@dataclass
class Ev:
    id: int
    timestamp: datetime
    event_type: str
    username: str | None = "alice"
    source_ip: str | None = "203.0.113.5"
    host: str | None = "web"


def failures(count, every=timedelta(seconds=10), start=START, first_id=1, **kw):
    return [Ev(first_id + i, start + every * i, "login_failed", **kw) for i in range(count)]


def rule_ids(events):
    return sorted(f.rule.id for f in run_rules(events))


def test_four_failures_stay_quiet_and_five_alert():
    assert rule_ids(failures(4)) == []
    assert rule_ids(failures(5)) == ["SSOC-001"]


def test_twenty_failures_escalate_to_brute_force():
    assert rule_ids(failures(19)) == ["SSOC-001"]
    (finding,) = run_rules(failures(20))
    assert (finding.rule.id, finding.severity, len(finding.event_ids)) == ("SSOC-002", "high", 20)


def test_slow_failures_outside_the_window_stay_quiet():
    assert rule_ids(failures(30, every=timedelta(minutes=9))) == []


def test_two_separate_bursts_make_two_findings():
    events = failures(5) + failures(5, start=START + timedelta(hours=2), first_id=100)
    assert rule_ids(events) == ["SSOC-001", "SSOC-001"]


def test_spraying_needs_five_different_accounts():
    def spray(users):
        return [Ev(i, START + timedelta(seconds=i), "login_failed", username=f"user{i}") for i in range(users)]

    assert rule_ids(spray(4)) == []
    assert rule_ids(spray(5)) == ["SSOC-003"]


def test_success_after_failures_is_critical():
    events = failures(5) + [Ev(50, START + timedelta(minutes=2), "login_success")]
    assert rule_ids(events) == ["SSOC-001", "SSOC-004"]


def test_success_without_enough_failures_is_quiet():
    events = failures(2) + [Ev(50, START + timedelta(minutes=2), "login_success")]
    assert rule_ids(events) == []


def test_success_from_another_address_is_not_a_compromise():
    events = failures(5) + [Ev(50, START + timedelta(minutes=2), "login_success", source_ip="192.0.2.1")]
    assert "SSOC-004" not in rule_ids(events)


def test_privilege_use_is_linked_only_after_a_suspicious_login():
    sudo = Ev(60, START + timedelta(minutes=5), "privilege_escalation", source_ip=None)
    success = Ev(50, START + timedelta(minutes=2), "login_success")
    assert "SSOC-005" in rule_ids(failures(5) + [success, sudo])
    assert rule_ids([success, sudo]) == []


def test_demo_data_raises_exactly_the_planted_patterns(client):
    client.post("/api/demo/reset")
    alerts = client.get("/api/alerts?dataset=demo").json()["items"]
    found = sorted((a["rule_id"], a["source_ip"]) for a in alerts)
    assert found == [
        ("SSOC-001", "203.0.113.99"),
        ("SSOC-002", "203.0.113.45"),
        ("SSOC-003", "198.51.100.23"),
        ("SSOC-004", "203.0.113.99"),
        ("SSOC-005", "203.0.113.99"),
    ]
    assert [a["severity"] for a in alerts][:2] == ["critical", "critical"]


def test_live_alert_escalates_in_place_and_keeps_its_status(client, monkeypatch):
    monkeypatch.setenv("INGEST_API_KEY", "test-key")

    def send(first, last):
        events = [{"timestamp": (START + timedelta(seconds=i)).isoformat(), "event_type": "login_failed",
                   "username": "root", "source_ip": "203.0.113.5"} for i in range(first, last)]
        assert client.post("/api/events", json={"events": events},
                           headers={"X-API-Key": "test-key"}).status_code == 201

    send(0, 6)
    (alert,) = client.get("/api/alerts?dataset=live").json()["items"]
    client.patch(f"/api/alerts/{alert['id']}", json={"status": "investigating"})
    send(6, 25)

    (updated,) = client.get("/api/alerts?dataset=live").json()["items"]
    assert updated["id"] == alert["id"]
    assert (updated["rule_id"], updated["status"], updated["event_count"]) == ("SSOC-002", "investigating", 25)
    assert len(client.get(f"/api/alerts/{alert['id']}").json()["events"]) == 25
    assert client.get("/api/alerts?dataset=demo").json()["total"] == 0
