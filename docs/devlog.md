# Devlog

## Day 1
- Installed tools, started Postgres/Redis/Kafka with Docker Compose.
- Learned: containers vs images, Compose basics.

## Day 2
- FastAPI app with /health (liveness) and /health/ready (Postgres + Redis).
- Config from .env via pydantic-settings; no defaults for DB/Redis URLs.
- Learned: HTTP status codes, venvs, liveness vs readiness.
