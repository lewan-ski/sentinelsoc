def demo_alerts(client, dataset="demo"):
    return client.get(f"/api/alerts?dataset={dataset}").json()["items"]


def setup_incident(client):
    client.post("/api/demo/reset")
    alerts = demo_alerts(client)
    compromised = [a for a in alerts if a["source_ip"] == "203.0.113.99"]
    medium = next(a for a in compromised if a["severity"] == "medium")
    created = client.post("/api/incidents", json={"title": "r.devi account", "alert_ids": [medium["id"]]})
    assert created.status_code == 201
    return created.json(), compromised, medium


def test_incident_takes_the_highest_severity_and_marks_alerts_investigating(client):
    incident, compromised, medium = setup_incident(client)
    assert (incident["severity"], incident["alerts"][0]["status"]) == ("medium", "investigating")
    critical = next(a for a in compromised if a["severity"] == "critical")
    updated = client.post(f"/api/incidents/{incident['id']}/alerts", json={"alert_id": critical["id"]}).json()
    assert updated["severity"] == "critical"
    assert len(updated["alerts"]) == 2


def test_an_alert_belongs_to_only_one_incident(client):
    _, _, medium = setup_incident(client)
    again = client.post("/api/incidents", json={"title": "again", "alert_ids": [medium["id"]]})
    assert again.status_code == 409
    assert len(client.get("/api/incidents").json()) == 1


def test_closing_needs_a_resolution_and_resolves_alerts(client):
    incident, _, medium = setup_incident(client)
    url = f"/api/incidents/{incident['id']}"
    assert client.patch(url, json={"status": "closed"}).status_code == 422
    closed = client.patch(url, json={"status": "closed", "resolution": "Password reset."}).json()
    assert closed["closed_at"] is not None
    assert closed["alerts"][0]["status"] == "resolved"
    assert any(e["text"] == "Resolution: Password reset." for e in closed["timeline"])
    reopened = client.patch(url, json={"status": "investigating"}).json()
    assert reopened["closed_at"] is None


def test_timeline_is_in_time_order(client):
    incident, _, _ = setup_incident(client)
    client.post(f"/api/incidents/{incident['id']}/notes", json={"body": "Called the user."})
    timeline = client.get(f"/api/incidents/{incident['id']}").json()["timeline"]
    assert [e["time"] for e in timeline] == sorted(e["time"] for e in timeline)
    assert timeline[0]["kind"] == "alert"
    assert timeline[-1]["text"] == "Called the user."


def test_blank_and_oversized_notes_are_rejected(client):
    incident, _, _ = setup_incident(client)
    url = f"/api/incidents/{incident['id']}/notes"
    assert client.post(url, json={"body": "   "}).status_code == 422
    assert client.post(url, json={"body": "x" * 4001}).status_code == 422


def test_demo_reset_removes_demo_incidents(client):
    setup_incident(client)
    client.post("/api/demo/reset")
    assert client.get("/api/incidents").json() == []


def test_ip_report(client):
    client.post("/api/demo/reset")
    report = client.get("/api/ips/203.0.113.99").json()
    assert report["classification"].startswith("documentation")
    assert (report["failed_logins"], report["successful_logins"]) == (9, 1)
    assert report["usernames"][0]["name"] == "r.devi"
    assert {a["rule_id"] for a in report["alerts"]} == {"SSOC-001", "SSOC-004", "SSOC-005"}
    assert client.get("/api/ips/not-an-ip").status_code == 422
    assert client.get("/api/ips/203.0.113.99?dataset=live").json()["total_events"] == 0


def test_cross_site_writes_are_blocked(client):
    response = client.post("/api/demo/reset", headers={"Sec-Fetch-Site": "cross-site"})
    assert response.status_code == 403
    assert client.post("/api/demo/reset", headers={"Sec-Fetch-Site": "same-origin"}).status_code == 200
