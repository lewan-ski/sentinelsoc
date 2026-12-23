# SentinelSOC

An AI-assisted Security Operations Center dashboard: collect security events, detect suspicious behaviour, and investigate it.

![CI](https://github.com/lewan-ski/sentinelsoc/actions/workflows/ci.yml/badge.svg)

![Dashboard showing open alerts, a login timeline and the alerts that need attention first](docs/screenshots/dashboard.png)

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
- Charts alerts by rule, ATT&CK technique and status, the most targeted accounts, false positive rate and time to close.
- Writes an investigation summary on request: by Claude if you enable it, by plain rules if you do not.

All demo data is **synthetic**: messages are tagged `[SYNTHETIC]`, IP addresses come from the documentation ranges, and users and hosts are invented. Nothing in it is a real attack.

## Screenshots

| Alert with its evidence | Incident timeline |
|---|---|
| ![Alert detail](docs/screenshots/alert.png) | ![Incident](docs/screenshots/incident.png) |

![Analytics](docs/screenshots/analytics.png)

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

## AI summaries (optional)

Off by default. The app is fully usable without them.

To enable them, set `AI_SUMMARIES=true` and give the backend Claude API credentials: run
`ant auth login` ([CLI quickstart](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)),
or set `ANTHROPIC_API_KEY`. With Docker, put the key in `.env`. The default model is
`claude-opus-5-6` (change it with `AI_MODEL`); it needs 30-day data retention on your API
organisation, and each summary is a billed request.

What protects the analyst:

- Demo evidence can be summarised once AI is on. **Live evidence is not sent** unless you also set `AI_ALLOW_LIVE_DATA=true`.
- Log text is sent as data, never as instructions, and the model has no tools.
- Every event id the model cites is checked against the evidence; unknown ones raise a warning.
- Each summary says whether AI or rules wrote it. Refusals and errors fall back to rules.

These reduce the risk of a misleading summary but do not remove it. Check claims against the evidence.

## Tests

```bash
cd backend && python -m pytest
```

## Security notes and limits

- There is **no user login**. Run it on your own machine; Docker publishes it on `127.0.0.1` only. Do not expose it to a network.
- Live ingestion is off until you set an API key.
- Write requests sent from another website are refused, but anyone who can reach the port can still change alerts and incidents.
- This is a learning and portfolio project, not a replacement for a production SIEM.
- The AI path is tested against a simulated API, not the live service.

## Licence

MIT
