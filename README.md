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
cp .env.example .env
docker compose up -d --wait db
```

PostgreSQL 17 listens on `localhost:5433`, avoiding clashes with a local PostgreSQL on 5432.
Data persists in a Docker volume; `docker compose down` stops the database and keeps it.

## Backend

```bash
cd backend
uv sync
cp .env.example .env
uv run uvicorn app.main:app --reload
```

The API runs at http://localhost:8000.

- `GET /health`: the process is running. Does not depend on PostgreSQL.
- `GET /ready`: the API can reach PostgreSQL. Returns 503 when it cannot.

`DATABASE_URL` is required, either as an environment variable or in `backend/.env`. It must
match the PostgreSQL settings in the root `.env`, which Docker Compose reads.

`uv sync` installs the exact versions in `uv.lock`, including the dev tools. Use `uv add <package>`
to add a dependency, and commit `uv.lock` along with `pyproject.toml`.

Checks:

```bash
uv run pytest                    # unit tests, no database needed
uv run pytest -m integration     # needs the PostgreSQL container running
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
