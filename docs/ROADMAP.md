# Roadmap

All five phases are built. Each ended with passing tests.

| Phase | Scope | Done when |
|---|---|---|
| 1. Foundation | Data model, ingestion API, OpenSSH log parser, synthetic demo data, UI shell, Docker Compose, CI | Events can be loaded and listed; demo and live data never mix |
| 2. Detection engine | Failed-login, brute-force, password-spraying, success-after-failures and privilege-use rules; severity; alerts | Every rule has tests that show it fires and stays quiet |
| 3. SOC dashboard | Overview metrics, charts, alert queue with filters, live refresh | An analyst can see what needs attention at a glance |
| 4. Investigation | Alert detail with evidence, IP investigation, incidents with status, notes and timeline | An alert can be taken from triage to a closed incident |
| 5. Analytics and AI | Analytics page, AI investigation summaries with a rule-based fallback, screenshots, final docs | Summaries cite only stored evidence and are clearly labelled |

## Design decisions

- **Two datasets, `demo` and `live`.** Every row carries a `dataset` value and every query filters on it. Detection runs on one dataset at a time.
- **PostgreSQL in Docker, SQLite for quick local work and unit tests.** CI runs the tests against both.
- **Polling, not WebSockets.** A short refresh interval is enough for this scale and is much simpler.
- **Detection rules are plain Python functions.** They are easy to read, test and explain.
- **AI is optional.** Without an API key the app still works and says the summary is rule-based.

## Out of scope

User accounts, multi-tenancy, agents on endpoints, automatic blocking.
