<div align="center">

# 🛡️ SentinelSOC

**A small, readable Security Operations Center: ingest logs, detect attacks, investigate and close the case.**

[![CI](https://github.com/lewan-ski/sentinelsoc/actions/workflows/ci.yml/badge.svg)](https://github.com/lewan-ski/sentinelsoc/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-20232A?logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker_Compose-2496ED?logo=docker&logoColor=white)
[![Licence: MIT](https://img.shields.io/badge/Licence-MIT-green)](LICENSE)

[Features](#-features) · [Quick start](#-quick-start) · [Detection rules](#-detection-rules) · [Architecture](#-architecture) · [Security](#-security-and-limits)

<img src="docs/screenshots/dashboard.png" alt="SentinelSOC dashboard showing open alerts by severity, a 24-hour login timeline, top failing source IPs and the alerts that need attention first" width="100%">

</div>

## 🎯 Why

Security analysts spend much of their day deciding which of many log lines matter. SentinelSOC shows that whole workflow end to end, in a codebase small enough to read in one sitting. Every alert can be traced to the exact events that caused it, and every rule can be explained and tested.

```mermaid
flowchart LR
    A[Ingest logs] --> B[Detect] --> C[Triage] --> D[Investigate] --> E[Close with notes]
```

## ✨ Features

| | Feature | What you get |
|---|---|---|
| 📥 | **Log ingestion** | JSON events or raw Linux `auth.log` lines (OpenSSH and sudo), protected by an API key |
| 🔎 | **Detection engine** | Five rules mapped to MITRE ATT&CK, re-run on every ingest without duplicating alerts |
| 📊 | **SOC dashboard** | Open alerts by severity, 24-hour login timeline, top failing addresses, 10-second refresh |
| 🚨 | **Alert triage** | Severity-ordered queue with filters, status changes and the evidence behind each alert |
| 🌐 | **IP investigation** | Accounts tried, hosts touched, alerts and events for any source address |
| 🗂️ | **Incidents** | Group alerts, track status, add notes and read one timeline. Closing needs a written resolution |
| 📈 | **Analytics** | Alerts by rule and technique, most targeted accounts, false positive rate, time to close |
| 📝 | **Investigation summaries** | Rule-based by default; optional AI with your own API key |

## 📸 Screenshots

| Alert with its evidence | Incident timeline |
|---|---|
| <img src="docs/screenshots/alert.png" alt="Alert detail page with rule, ATT&CK technique, triage controls and evidence events"> | <img src="docs/screenshots/incident.png" alt="Incident page with linked alerts and a timeline of activity and analyst notes"> |

<details>
<summary><b>Analytics page</b></summary>
<br>
<img src="docs/screenshots/analytics.png" alt="Analytics page with alerts by rule, technique and status, and the most targeted accounts">
</details>

## 🚀 Quick start

```bash
git clone https://github.com/lewan-ski/sentinelsoc.git
cd sentinelsoc
cp .env.example .env      # set POSTGRES_PASSWORD (letters and numbers)
docker compose up -d --build
```

Open <http://127.0.0.1:8080> and press **Load demo data**.

### Try it in two minutes

1. On **Overview**, find the critical alert *Possible account compromise*.
2. Open it and read the evidence: nine failed logins, then a success.
3. Click the source IP to see everything else that address did.
4. Go back, press **Open incident**, add a note and close it with a resolution.

> [!NOTE]
> All demo data is **synthetic**. Messages are tagged `[SYNTHETIC]`, IP addresses come from the ranges reserved for documentation, and users and hosts are invented. Nothing in it is a real attack.

<details>
<summary><b>Run without Docker</b> (uses SQLite)</summary>

In two terminals:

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

Then open the address Vite prints, usually <http://localhost:5173>.
</details>

<details>
<summary><b>Send your own logs</b></summary>
<br>

Set `INGEST_API_KEY` before starting the backend, then:

```bash
curl -X POST http://127.0.0.1:8080/api/events/auth-log \
  -H "X-API-Key: $INGEST_API_KEY" -H "Content-Type: text/plain" \
  --data-binary @auth.log
```

Without Docker, use port `8000`. Switch the dashboard to **Live** to see your data.

Only send logs from systems you own or are authorised to monitor.
</details>

## 🧠 Detection rules

| Rule | Fires when | Severity | MITRE ATT&CK |
|---|---|---|---|
| `SSOC-001` Repeated failed logins | 5+ failures, one account and address, 10 min | 🟡 Medium | T1110.001 |
| `SSOC-002` Brute force | 20+ of the same | 🟠 High | T1110.001 |
| `SSOC-003` Password spraying | One address fails on 5+ accounts in 10 min | 🟠 High | T1110.003 |
| `SSOC-004` Success after failures | A success following 5+ failures | 🔴 Critical | T1078 |
| `SSOC-005` Privilege use after it | `sudo` by that account within 30 min | 🔴 Critical | T1548.003 |

Each rule is a plain function in [`rules.py`](backend/app/detection/rules.py), tested both for when it should fire and when it should stay quiet. Likely false positives are [documented per rule](docs/ARCHITECTURE.md#detection-rules).

## 🏗 Architecture

```mermaid
flowchart LR
    L[auth.log / JSON] -->|API key| API[FastAPI]
    API --> DB[(PostgreSQL)]
    API --> R[Detection rules]
    R --> DB
    UI[React + Tailwind] <-->|REST| API
    API -.->|opt-in, live data only| AI[Claude API]
```

```
backend/app/     API, detection rules, log parser, summaries
backend/tests/   detection, ingestion, investigation and summary tests
frontend/src/    React pages and components
docs/            architecture, roadmap, screenshots
```

More detail in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). How it was phased: [docs/ROADMAP.md](docs/ROADMAP.md).

## 🤖 AI summaries (bring your own API key)

The demo always uses the rule-based summary, makes **no API calls and costs nothing**. No API key is included with this project.

<details>
<summary><b>Enable AI for your own live data</b></summary>
<br>

Set `AI_SUMMARIES=true` and `ANTHROPIC_API_KEY` (with Docker, in `.env`). Signing in with `ant auth login` ([CLI quickstart](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)) also works. The default model is `claude-opus-5-6` (change it with `AI_MODEL`); it needs 30-day data retention on your API organisation. Each summary is billed to your key, so set a spend limit in the Claude Console.

- Turning AI on **sends evidence from live data to the Claude API**, only when you press **Summarise**.
- Log text is sent as data, never as instructions, and the model has no tools.
- Every event id the model cites is checked against the evidence; unknown ones raise a warning.
- Each summary says whether AI or rules wrote it. Refusals and errors fall back to rules.

These reduce the risk of a misleading summary but do not remove it. The AI path is tested against a simulated API, not the live service.
</details>

## ✅ Tests

```bash
cd backend && python -m pytest
```

CI runs the tests on SQLite and PostgreSQL, lints and builds the frontend, then starts the full Docker Compose stack and smoke-tests it.

## 🔒 Security and limits

- There is **no user login**. Run it on your own machine; Docker publishes it on `127.0.0.1` only. Do not expose it to a network.
- Live ingestion is off until you set an API key, and clients cannot write into the demo dataset.
- Write requests sent from another website are refused, but anyone who can reach the port can still change alerts and incidents.
- Rule thresholds are fixed, so slow attacks below them go undetected.
- This is a learning and portfolio project, not a replacement for a production SIEM.

## 📄 Licence

[MIT](LICENSE)
