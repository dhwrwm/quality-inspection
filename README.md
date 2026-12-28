# Quality Inspection

AI-assisted manufacturing quality inspection application.

Under construction: the backend APIs exist. The frontend does not yet.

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
- Node.js 22.18+ or 24+, and npm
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
- `GET /users`: lists the demo users. `GET /batches`: lists the batches.
- `POST /analyses`: uploads a photo (JPEG, PNG or WebP, up to 10 MB) and returns the AI's
  prediction. Quality Engineers only.
- `GET /analyses/{id}/image`: serves the photo. Open to anyone with the ID, because `<img>` tags
  cannot send the user header.
- `POST /inspections`: records an engineer's decision on an AI analysis. Quality Engineers only.
- `GET /inspections`: lists inspections, newest first. Both roles. Filter with `defect_type` and
  `batch_id`; page with `limit` (default 20, at most 100) and `offset`.
- `GET /inspections/{id}`: one inspection, with the AI provider and model. Both roles.
- `GET /dashboard`: summarises all inspections, or one batch with `batch_id`. Both roles.

Dashboard figures use the engineer's final decision. Defect Rate is rejected ÷ total inspected. AI
Acceptance Rate is accepted ÷ inspections that had an AI prediction: failed AI calls are left out,
because there was nothing to accept or override. A rate is `null` when there is nothing to measure.

Interactive documentation is at http://localhost:8000/docs.

The `X-User-Id` header selects the acting demo user, and the API looks up that user's role in the
database. This is deliberately not real authentication: anyone can send another user's ID.

| Demo user | `X-User-Id` |
|---|---|
| Priya Singh, Quality Engineer | `00000000-0000-4000-8000-000000000001` |
| Daniel Reyes, Production Supervisor | `00000000-0000-4000-8000-000000000002` |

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

## Vision AI

Photos are classified by Google Gemini, model `gemini-3.5-flash-lite`. It has a free tier, accepts
images and can be asked for an answer in a fixed structure. It has cost nothing so far.

Create a key in [Google AI Studio](https://aistudio.google.com) and add it to the root `.env`:

```bash
GEMINI_API_KEY='your-key'
```

Without a key everything else still works, and photos can be classified manually. Set
`GEMINI_MODEL` to try another model. On the free tier, Google may use the photos to improve its
products and human reviewers may see them, so upload nothing confidential. Google's terms require
the paid tier to offer the app to users in the EEA, the UK or Switzerland.

The answer is validated against the defect taxonomy and never trusted as it is. If Google is
overloaded (503) the call is retried once. If the AI is slow, unavailable or gives an unusable answer, the analysis is saved as failed with a reason, and the
engineer classifies the photo manually. Automated tests never call Google.

Known limitations: photos are kept in `backend/uploads/` on local disk, and an analysis stays
pending if the server stops or the database fails during the AI call. Uploading the photo again
creates a new analysis.

## Frontend

```bash
cd frontend
npm install
npm run dev
```

The application runs at http://localhost:3000. It needs the backend running, and expects it at
`http://127.0.0.1:8000`. Set `API_URL` to use another address.

Pages load their data on the server, so the browser never calls the API directly. The role switch
in the header stores the chosen demo user in a cookie, and the server sends it as `X-User-Id`.

Form controls come from [shadcn/ui](https://ui.shadcn.com), which copies its components into
`src/components/ui/`. Colours are design tokens in `src/app/globals.css`. Add a component with
`npx shadcn@latest add <name>`.

Checks:

```bash
npm test                         # unit tests, no backend needed
npm run lint
npm run build
```

## Pre-commit checks

[pre-commit](https://pre-commit.com) runs these before every commit, and any failure blocks it:

| Check | Backend | Frontend |
|---|---|---|
| Unit tests | pytest | Vitest |
| Dependency scan | pip-audit | npm audit |
| Lint and format | Ruff | ESLint |

The hooks are defined in `.pre-commit-config.yaml`. Git does not install hooks when cloning, so
install them once, after `uv sync` and `npm install`:

```bash
cd backend
uv run pre-commit install
```

To verify that the hook is active, make an empty commit and check that the seven results are
printed. The second command removes that commit, and must only run if the first succeeded:

```bash
git commit --allow-empty -m "test hook" && git reset --soft HEAD~1
```

To run the checks without committing, from `backend/`:

```bash
uv run pre-commit run --all-files
```

The dependency scans need a network connection.
