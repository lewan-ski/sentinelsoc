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
| `backend/app/routers/` | HTTP endpoints |
| `frontend/src/` | React UI; `useApi.ts` polls the API |
| `frontend/nginx.conf` | Serves the UI and forwards `/api` to the backend |

## Data flow

1. A sender posts JSON events or `auth.log` text with an API key.
2. The input is validated; lines that cannot be parsed are counted and skipped.
3. Events are stored with `dataset = live`. The client cannot choose the dataset.
4. The UI reads one dataset at a time.

## API

| Method and path | Purpose |
|---|---|
| `GET /api/health` | Liveness check |
| `POST /api/events` | Ingest JSON events (key required) |
| `POST /api/events/auth-log` | Ingest `auth.log` text (key required) |
| `POST /api/demo/reset` | Rebuild the demo dataset only |
| `GET /api/events` | List, filter and search events |
| `GET /api/summary` | Counts for one dataset |

Interactive docs: `http://127.0.0.1:8000/docs` when running the backend directly.
