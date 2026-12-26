# Devlog

## Day 1
- Installed tools, started Postgres/Redis/Kafka with Docker Compose.
- Learned: containers vs images, Compose basics.

## Day 2
- FastAPI app with /health (liveness) and /health/ready (Postgres + Redis).
- Config from .env via pydantic-settings; no defaults for DB/Redis URLs.
- Learned: HTTP status codes, venvs, liveness vs readiness.

## Day 3
- Added SQLAlchemy models (users, agents, tokens, mandates, payments) and the first Alembic migration.
- Money is NUMERIC(12,2) not float; CHECK constraints stop overspent mandates at the database level.
- Learned: primary/foreign keys, constraints, migrations, why float is unsafe for money.

## Day 4
- Added POST /mandates, GET /mandates/{id}, POST /payments with Idempotency-Key.
- Decision rules live in a pure function (app/decision.py) with reason codes.
- Retry with the same key replays the stored result; same key + different body -> 422.
- Known gap: balance update is not locked yet (race condition), fixed on Day 5.
