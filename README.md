# Quality Inspection

AI-assisted manufacturing quality inspection application.

The repository currently contains the project bootstrap and database setup only.

## Structure

```text
quality-inspection/
├── backend/              # FastAPI application (Python 3.12+)
│   ├── app/
│   │   ├── core/         # Configuration
│   │   └── db/           # Declarative base, engine and sessions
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
uv run python -m app.seed       # add demo users, safe to repeat
uv run uvicorn app.main:app --reload
```

The API runs at http://localhost:8000.

- `GET /health`: the process is running. Does not depend on PostgreSQL.
- `GET /health/ready`: the API can reach PostgreSQL. Returns 503 when it cannot.

The backend and Docker Compose share the `POSTGRES_*` settings in the root `.env`. The backend
requires all of them except `POSTGRES_SSL_MODE`; environment variables take precedence over the
file. Set `POSTGRES_SSL_MODE` for a hosted database, to refuse unencrypted connections.

`uv sync` installs the exact versions in `uv.lock`, including the dev tools. Use `uv add <package>`
to add a dependency, and commit `uv.lock` along with `pyproject.toml`.

The seed script (`backend/app/seed.py`) adds one demo user per role: a Quality Engineer and a
Production Supervisor. Run it after the migrations. It skips rows that already exist, so repeating
it creates no duplicates and keeps your changes.

After changing a model, generate a migration, review it, then apply it with `upgrade head`. New
models must also be imported in `app/db/models.py`.

```bash
uv run alembic revision --autogenerate --rev-id 0002 -m "describe the change"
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
