# SentinelSOC

An AI-assisted Security Operations Center dashboard: collect security events, detect suspicious behaviour, and investigate it.

> **Status:** Phase 4 of 5. Ingestion, detection, the dashboard and investigation work. Analytics and AI summaries are [on the roadmap](docs/ROADMAP.md) and not built yet.

## Mission

Security analysts spend much of their day deciding which of many log lines matter. SentinelSOC is a small, readable SOC that shows that workflow end to end: ingest, detect, triage, investigate, report. It is built to be understood, so every detection can be explained and tested.

## What it does today

- Accepts events as JSON or as raw Linux `auth.log` lines (OpenSSH and sudo).
- Keeps two datasets apart: **demo** (synthetic) and **live** (what you send in).
- Runs five detection rules (repeated failures, brute force, password spraying, success after failures, privilege use), each mapped to MITRE ATT&CK and [documented with its false positives](docs/ARCHITECTURE.md#detection-rules).
- Shows a dashboard with open alerts by severity, a 24-hour login timeline and the top failing addresses, refreshed every 10 seconds.
- Has an alert queue with severity and status filters, and a searchable event browser.
- Shows each alert with its evidence, and everything stored about a source IP.
- Tracks incidents: group alerts, move them through open, investigating, contained and closed, add notes and read one timeline. Closing needs a written resolution.

All demo data is **synthetic**: messages are tagged `[SYNTHETIC]`, IP addresses come from the documentation ranges, and users and hosts are invented. Nothing in it is a real attack.

## How it works

```
auth.log / JSON ──> FastAPI ──> PostgreSQL
                       │
React + Tailwind <─────┘  (REST, polled)
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for what each part does.

## Run with Docker

```bash
cp .env.example .env      # set POSTGRES_PASSWORD
docker compose up -d --build
```

Open <http://127.0.0.1:8080> and press **Load demo data**.

## Run without Docker

Uses SQLite. In two terminals:

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

```bash
cd frontend
npm install
npm run dev
```

## Send your own logs

Set `INGEST_API_KEY` before starting the backend, then:

```bash
curl -X POST http://127.0.0.1:8080/api/events/auth-log \
  -H "X-API-Key: $INGEST_API_KEY" -H "Content-Type: text/plain" \
  --data-binary @auth.log
```

Only send logs from systems you own or are authorised to monitor.

## Tests

```bash
cd backend && python -m pytest
```

## Security notes and limits

- There is **no user login**. Run it on your own machine; Docker publishes it on `127.0.0.1` only. Do not expose it to a network.
- Live ingestion is off until you set an API key.
- Write requests sent from another website are refused, but anyone who can reach the port can still change alerts and incidents.
- This is a learning and portfolio project, not a replacement for a production SIEM.

## Licence

MIT
