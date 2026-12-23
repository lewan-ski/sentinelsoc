# Architecture

## Components

| Component | Purpose |
|---|---|
| `backend/app/main.py` | Builds the FastAPI app and creates tables on start |
| `backend/app/config.py` | Reads settings and secrets from the environment |
| `backend/app/models.py` | Database tables |
| `backend/app/schemas.py` | Validates and limits everything that comes in |
| `backend/app/parsers.py` | Turns OpenSSH and sudo log lines into events |
| `backend/app/demo.py` | Generates the synthetic demo scenario |
| `backend/app/ingest.py` | Stores events in the dataset the server chose |
| `backend/app/detection/rules.py` | Detection rules as pure functions |
| `backend/app/detection/engine.py` | Turns findings into alerts, without duplicates |
| `backend/app/ai.py` | Builds evidence, asks Claude or applies rules, checks citations |
| `backend/app/routers/` | HTTP endpoints |
| `frontend/src/` | React UI; `useApi.ts` polls the API |
| `frontend/nginx.conf` | Serves the UI and forwards `/api` to the backend |

## Data flow

1. A sender posts JSON events or `auth.log` text with an API key.
2. The input is validated; lines that cannot be parsed are counted and skipped.
3. Events are stored with `dataset = live`. The client cannot choose the dataset.
4. Detection runs on that dataset after every ingest. A finding that already has an alert updates it and keeps the analyst's status.
5. The UI reads one dataset at a time.

## API

| Method and path | Purpose |
|---|---|
| `GET /api/health` | Liveness check |
| `POST /api/events` | Ingest JSON events (key required) |
| `POST /api/events/auth-log` | Ingest `auth.log` text (key required) |
| `POST /api/demo/reset` | Rebuild the demo dataset only |
| `GET /api/events` | List, filter and search events |
| `GET /api/summary` | Counts for one dataset |
| `GET /api/alerts` | Alerts, most severe first |
| `GET /api/alerts/{id}` | One alert with its evidence events |
| `PATCH /api/alerts/{id}` | Change an alert's status |
| `GET /api/rules` | The detection rules |
| `GET /api/overview` | Dashboard counts, timeline and top sources |
| `GET /api/ips/{ip}` | Stored activity and alerts for one address |
| `GET, POST /api/incidents` | List incidents, or open one from alerts |
| `GET, PATCH /api/incidents/{id}` | Read an incident with its timeline, or change its status |
| `POST /api/incidents/{id}/alerts` | Link another alert |
| `POST /api/incidents/{id}/notes` | Add an analyst note |
| `GET /api/analytics` | Alert and incident trends |
| `POST /api/alerts/{id}/summary`, `POST /api/incidents/{id}/summary` | Summarise the stored evidence |

Interactive docs: `http://127.0.0.1:8000/docs` when running the backend directly.

## Detection rules

| Rule | Fires when | Severity | MITRE ATT&CK | Likely false positives |
|---|---|---|---|---|
| SSOC-001 Repeated failed logins | 5+ failures, one account and address, 10 min | Medium | T1110.001 | Forgotten password, stale saved credential |
| SSOC-002 Brute force | 20+ of the same | High | T1110.001 | A misconfigured script retrying |
| SSOC-003 Password spraying | One address fails on 5+ accounts in 10 min | High | T1110.003 | Many users behind one NAT or VPN address |
| SSOC-004 Success after failures | A success following 5+ failures | Critical | T1078 | A user who finally remembered the password |
| SSOC-005 Privilege use after it | `sudo` by that account within 30 min | Critical | T1548.003 | The same user doing normal admin work |

Limits: thresholds are fixed in `rules.py`; a run reads the newest 50,000 authentication events; slow attacks below the thresholds are not detected; uploading the same log twice stores it twice.

## Incident workflow

```
alert (new) --open incident--> open --> investigating --> contained --> closed
```

- An alert belongs to at most one incident, and both are in the same dataset.
- Linking an alert marks it *investigating* and raises the incident to the highest severity linked.
- Closing requires a resolution and marks the alerts *resolved* (false positives stay as they are).
- The timeline merges when the activity happened (alerts) with what the analyst did (notes).

## AI summary flow

```
stored alerts + evidence (newest 100 events, long fields clipped)
        |
   live dataset  and  AI_SUMMARIES=true?   (demo data never reaches the AI)
      |no                         |yes
      |                    Claude (no tools)
      |                           |
      |                  refusal or error? ---yes---> rules
      v                           |no
 rule-based summary        check cited event ids ---> summary + warnings
```

Text in a log can try to steer the model (prompt injection). The design assumes it might
succeed: the worst outcome is a wrong summary that is labelled as AI-written, shown as
plain text next to the evidence, with no ability to change data.
