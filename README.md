# MandateGuard
A payment authorization gateway for AI agents. It checks that an agent is who it claims to be, that the user allowed this purchase (a "mandate"), and that the transaction doesn't look fraudulent, then records a tamper-evident audit trail.

## Problem
When an AI agent buys something for you, how does the system know you approved it, that the request wasn't forged or replayed, and who is responsible if something goes wrong?

## Planned features
- Spend mandates (amount, merchant, expiry)
- Idempotent payment API (safe retries)
- Fake-card tokenization
- Signed agent requests with replay protection
- Kafka event stream and hash-chained audit log
- ML fraud scoring with explanations
- MCP tool so an LLM agent can attempt purchases

## Tech
Python, FastAPI, PostgreSQL, Redis, Kafka, scikit-learn, Docker

## Status
Day 4: Mandate and payment API with idempotency.

> Uses fake card numbers and synthetic data only.

## Run locally
```bash
docker compose -f infra/docker-compose.yml up -d
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```
API docs at http://127.0.0.1:8000/docs

## API (so far)
| Method | Path | Purpose |
|---|---|---|
| POST | /mandates | Create a spend mandate for an agent |
| GET | /mandates/{id} | Read a mandate and its spent total |
| POST | /payments | Attempt a payment (requires `Idempotency-Key` header) |
| GET | /health, /health/ready | Liveness and readiness |
