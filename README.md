# PR Guard :: Async AI Code Review Backend

A production shaped, event-driven backend that ingests pull request diffs, enforces idempotency and atomic organization quotas, dispatches reviews asynchronously via RabbitMQ, and executes a multi-step **LangGraph** review agent (`parse_diff → review_code → critic_filter`) with findings and trace steps persisted in PostgreSQL.

## Architecture

```text
Client / Git Webhook
        │
        ▼
FastAPI (app/main.py + app/api/router/)
  - Pydantic validation (extra="forbid")
  - PostgreSQL UNIQUE idempotency_key (blocks duplicate webhooks -> 409)
  - Atomic Postgres UPDATE ... WHERE used < max (0 quota overspends -> 429)
  - Returns 202 Accepted immediately
        │
        ▼
RabbitMQ Durable Queue (app/queue/rabbitmq.py)
  - Persistent messages + manual ack + prefetch_count=1
        │
        ▼
Background Worker (app/workers/review_worker.py)
  - LangGraph 3-node pipeline (app/agent/graph.py):
      1. parse_diff    -> splits diff & skips lockfiles / minified assets
      2. review_code   -> scans added lines for bugs & security issues
      3. critic_filter -> removes low-signal noise
  - Saves findings, trace_steps, and status="completed" to PostgreSQL
```

## Tech Stack
- **API:** FastAPI, Uvicorn, Pydantic v2 (`pydantic-settings`)
- **Database:** PostgreSQL 16, SQLAlchemy 2.0 (`psycopg3`)
- **Async Queue:** RabbitMQ 3 (`pika`)
- **Agent Orchestration:** LangGraph
- **Infrastructure:** Docker Compose

## Quickstart

### 1. Start Infrastructure (Postgres + RabbitMQ)
```powershell
docker compose up -d
```

### 2. Sync Database Tables
```powershell
python -c "from app.db.session import engine; from app.db.models import Base; Base.metadata.create_all(engine)"
```
*(If upgrading from an older Phase 2 table, drop & recreate `review_runs` first or run the ALTER statements shown in your migration note.)*

### 3. Run API + Worker (2 Terminals)
```powershell
# Terminal 1 — FastAPI
uvicorn app.main:app --reload

# Terminal 2 — RabbitMQ Worker
python -m app.workers.review_worker
```

Open **`http://127.0.0.1:8000/docs`** for interactive Swagger UI.

## Key API Endpoints
- `GET /health` — DB-backed readiness check (`200` / `503`)
- `POST /api/v1/reviews` — Submit a PR diff (`202 Accepted`, `409` duplicate, `429` quota exceeded)
- `GET /api/v1/reviews` — List recent review runs (filterable by `?org_id=...`)
- `GET /api/v1/reviews/{id}` — Fetch status, `findings`, and LangGraph `trace_steps`
- `PUT /api/v1/quotas/{org_id}` — Set or reset an organization's review quota
- `GET /api/v1/quotas/{org_id}` — Check current quota usage

## Benchmarks (Reproducible Resume Numbers)
Run with FastAPI running locally:
```powershell
python benchmarks/idempotency_test.py   # 20 concurrent replays -> 1x 202, 19x 409 (0 duplicates)
python benchmarks/concurrency_test.py   # 20 concurrent PRs vs quota=5 -> 5x 202, 15x 429 (0 overspends)
```

### Measured Local Results
| Benchmark | Scenario | Result |
| :--- | :--- | :--- |
| **Idempotency** | 20 concurrent replays of the same `idempotency_key` | **1× `202`**, **19× `409`**, **0 duplicates** |
| **Atomic Quota Enforcement** | 20 concurrent PR submissions vs. `max_reviews = 5` | **5× `202`**, **15× `429`**, **0 overspends** (`p50: 335.0 ms`, `p95: 365.1 ms`) |
