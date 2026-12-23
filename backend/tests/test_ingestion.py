from datetime import datetime, timezone

from app.parsers import parse_auth_line

NOW = datetime(2026, 12, 23, 12, 0, tzinfo=timezone.utc)
EVENT = {"timestamp": "2026-12-23T10:00:00Z", "event_type": "login_failed",
         "username": "alice", "source_ip": "192.0.2.5"}


def test_live_ingestion_is_disabled_without_a_key(client, monkeypatch):
    monkeypatch.delenv("INGEST_API_KEY", raising=False)
    assert client.post("/api/events", json={"events": [EVENT]}).status_code == 503


def test_live_ingestion_rejects_a_wrong_key(client, monkeypatch):
    monkeypatch.setenv("INGEST_API_KEY", "test-key")
    response = client.post("/api/events", json={"events": [EVENT]}, headers={"X-API-Key": "nope"})
    assert response.status_code == 401


def test_demo_and_live_data_stay_separate(client, monkeypatch):
    monkeypatch.setenv("INGEST_API_KEY", "test-key")
    client.post("/api/events", json={"events": [EVENT]}, headers={"X-API-Key": "test-key"})
    client.post("/api/demo/reset")
    client.post("/api/demo/reset")  # reloading the demo must not touch live rows

    live = client.get("/api/events?dataset=live").json()
    demo = client.get("/api/events?dataset=demo").json()
    assert live["total"] == 1
    assert demo["total"] > 200
    assert all(e["message"].startswith("[SYNTHETIC]") for e in demo["items"])


def test_client_cannot_choose_the_dataset(client, monkeypatch):
    monkeypatch.setenv("INGEST_API_KEY", "test-key")
    response = client.post("/api/events", json={"events": [{**EVENT, "dataset": "demo"}]},
                           headers={"X-API-Key": "test-key"})
    assert response.status_code == 422


def test_invalid_ip_is_rejected(client, monkeypatch):
    monkeypatch.setenv("INGEST_API_KEY", "test-key")
    response = client.post("/api/events", json={"events": [{**EVENT, "source_ip": "not-an-ip"}]},
                           headers={"X-API-Key": "test-key"})
    assert response.status_code == 422


def test_auth_log_upload_counts_skipped_lines(client, monkeypatch):
    monkeypatch.setenv("INGEST_API_KEY", "test-key")
    log = ("Dec 23 10:15:01 web sshd[99]: Failed password for invalid user admin from 203.0.113.7 port 5000 ssh2\n"
           "this is not a log line\n")
    response = client.post("/api/events/auth-log", content=log,
                           headers={"X-API-Key": "test-key", "Content-Type": "text/plain"})
    assert response.json() == {"dataset": "live", "accepted": 1, "skipped": 1}


def test_parser_reads_ssh_success_and_sudo():
    ok = parse_auth_line("Dec 23 10:15:01 web sshd[1]: Accepted publickey for bob from 192.0.2.9 port 22 ssh2", NOW)
    assert (ok.event_type, ok.username, ok.source_ip) == ("login_success", "bob", "192.0.2.9")
    sudo = parse_auth_line("2026-12-23T10:16:00+00:00 web sudo:      bob : TTY=pts/0 ; COMMAND=/bin/cat /etc/shadow", NOW)
    assert sudo.event_type == "privilege_escalation"


def test_parser_handles_the_new_year_boundary():
    event = parse_auth_line("Dec 31 23:59:00 web sshd[1]: Failed password for bob from 192.0.2.9 port 22 ssh2",
                            datetime(2027, 1, 1, 0, 5, tzinfo=timezone.utc))
    assert event.timestamp.year == 2026
