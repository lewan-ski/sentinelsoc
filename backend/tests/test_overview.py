def test_overview_of_empty_dataset(client):
    body = client.get("/api/overview?dataset=live").json()
    assert (body["total_events"], body["open_alerts"], body["timeline"], body["top_sources"]) == (0, 0, [], [])


def test_overview_matches_the_demo_scenario(client):
    client.post("/api/demo/reset")
    body = client.get("/api/overview").json()
    assert body["open_alerts"] == 5
    assert body["by_severity"] == {"critical": 2, "high": 2, "medium": 1, "low": 0}
    assert len(body["timeline"]) == 24
    assert body["top_sources"][0] == {"source_ip": "203.0.113.45", "failed": 40, "open_alerts": 1}


def test_closed_alerts_leave_the_open_counts(client):
    client.post("/api/demo/reset")
    first = client.get("/api/alerts").json()["items"][0]
    client.patch(f"/api/alerts/{first['id']}", json={"status": "false_positive"})
    assert client.get("/api/overview").json()["open_alerts"] == 4


def test_analytics(client):
    empty = client.get("/api/analytics").json()
    assert (empty["total_alerts"], empty["false_positive_rate"], empty["mean_minutes_to_close"]) == (0, 0, None)

    client.post("/api/demo/reset")
    alerts = client.get("/api/alerts").json()["items"]
    client.patch(f"/api/alerts/{alerts[0]['id']}", json={"status": "false_positive"})
    made = client.post("/api/incidents", json={"title": "case", "alert_ids": [alerts[1]["id"]]}).json()
    client.patch(f"/api/incidents/{made['id']}", json={"status": "closed", "resolution": "done"})

    body = client.get("/api/analytics").json()
    assert (body["total_alerts"], body["false_positive_rate"], body["closed_incidents"]) == (5, 0.2, 1)
    assert body["mean_minutes_to_close"] >= 0
    assert body["targeted_accounts"][0] == {"name": "admin", "count": 40}
