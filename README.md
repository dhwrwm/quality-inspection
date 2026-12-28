# Quality Inspection

AI-assisted manufacturing quality inspection application.

Under construction: the data model and the APIs for submitting and listing inspections and for
the dashboard exist. The AI analysis and frontend do not yet.

## Structure

```text
quality-inspection/
├── backend/              # FastAPI application (Python 3.12+)
│   ├── app/
│   │   ├── core/         # Configuration
│   │   ├── db/           # Declarative base, engine and sessions
│   │   └── modules/      # One folder per business capability
│   ├── migrations/       # Alembic database migrations
│   └── tests/
├── frontend/             # Next.js application (TypeScript, App Router, Tailwind CSS)
└── docker-compose.yml    # Local PostgreSQL
```

## Prerequisites

- [uv](https://docs.astral.sh/uv/) (installs Python 3.12 if needed)
- Node.js 20.9+ and npm
- Docker with Docker Compose

## Database

From the repository root:

```bash
cp .env.example .env    # then set POSTGRES_PASSWORD
docker compose up -d --wait db
```

PostgreSQL 17 listens on `localhost:5433`, avoiding clashes with a local PostgreSQL on 5432.
Data persists in a Docker volume; `docker compose down` stops the database and keeps it.

## Backend

```bash
cd backend
uv sync
uv run alembic upgrade head    # create or update the tables
uv run python -m app.seed       # add demo data, safe to repeat
uv run uvicorn app.main:app --reload
```

The API runs at http://localhost:8000.

- `GET /health`: the process is running. Does not depend on PostgreSQL.
- `GET /health/ready`: the API can reach PostgreSQL. Returns 503 when it cannot.
- `POST /inspections`: records an engineer's decision on an AI analysis. Quality Engineers only.
- `GET /inspections`: lists inspections, newest first. Both roles. Filter with `defect_type` and
  `batch_id`; page with `limit` (default 20, at most 100) and `offset`.
- `GET /dashboard`: summarises all inspections, or one batch with `batch_id`. Both roles.

Dashboard figures use the engineer's final decision. Defect Rate is rejected ÷ total inspected. AI
Acceptance Rate is accepted ÷ inspections that had an AI prediction: failed AI calls are left out,
because there was nothing to accept or override. A rate is `null` when there is nothing to measure.

Interactive documentation is at http://localhost:8000/docs.

The `X-User-Id` header selects the acting demo user, and the API looks up that user's role in the
database. This is deliberately not real authentication: anyone can send another user's ID.

| Demo user | `X-User-Id` |
|---|---|
| Quality Engineer | `00000000-0000-4000-8000-000000000001` |
| Production Supervisor | `00000000-0000-4000-8000-000000000002` |

The backend and Docker Compose share the `POSTGRES_*` settings in the root `.env`. The backend
requires all of them except `POSTGRES_SSL_MODE`; environment variables take precedence over the
file. Set `POSTGRES_SSL_MODE` for a hosted database, to refuse unencrypted connections.

`uv sync` installs the exact versions in `uv.lock`, including the dev tools. Use `uv add <package>`
to add a dependency, and commit `uv.lock` along with `pyproject.toml`.

The seed script (`backend/app/seed.py`) adds one demo user per role (a Quality Engineer and a
Production Supervisor) and two batches, `BATCH-001` and `BATCH-002`. Run it after the migrations.
It skips rows that already exist, so repeating it creates no duplicates and keeps your changes.

After changing a model, generate a migration, review it, then apply it with `upgrade head`. New
models must also be imported in `app/db/models.py`.

```bash
uv run alembic revision --autogenerate --rev-id 0004 -m "describe the change"
```

Alembic does not detect changes to CHECK constraints, including new enum values. Write those
migrations by hand.

Checks:

```bash
uv run pytest                    # unit tests, no database needed
uv run pytest -m integration     # needs the PostgreSQL container running, recreates <POSTGRES_DB>_test
uv run ruff check .
uv run ruff format --check .
```

## Frontend

```bash
cd frontend
npm install
npm run dev
```

The application runs at http://localhost:3000.

Checks:

```bash
npm run lint
npm run build
```

## Pre-commit checks

[pre-commit](https://pre-commit.com) runs these before every commit, and any failure blocks it:

| Check | Backend | Frontend |
|---|---|---|
| Unit tests | pytest | None yet |
| Dependency scan | pip-audit | npm audit |
| Lint and format | Ruff | ESLint |

The hooks are defined in `.pre-commit-config.yaml`. Git does not install hooks when cloning, so
install them once, after `uv sync` and `npm install`:

```bash
cd backend
uv run pre-commit install
```

To verify that the hook is active, make an empty commit and check that the six results are
printed. The second command removes that commit, and must only run if the first succeeded:

```bash
git commit --allow-empty -m "test hook" && git reset --soft HEAD~1
```

To run the checks without committing, from `backend/`:

```bash
uv run pre-commit run --all-files
```

The dependency scans need a network connection.
