# Quality Inspection

AI-assisted manufacturing quality inspection application. A Quality Engineer uploads a photo of a
unit, sees the AI's prediction, and accepts or overrides it. Production Supervisors can view the
inspections and the dashboard, but cannot log inspections.

To run it, follow [Prerequisites](#prerequisites), [Database](#database), [Backend](#backend) and
[Frontend](#frontend) in order. The Gemini API key is optional and goes in the root `.env`: see
[Vision AI](#vision-ai). Then open http://localhost:3000 and switch roles in the header.

Also here: [Tests](#tests), [Pre-commit checks](#pre-commit-checks),
[Architecture decisions](#architecture-decisions) and [Known limitations](#known-limitations).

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
│   └── src/
│       ├── app/          # Pages and the photo route
│       ├── components/   # Shared components, with shadcn/ui in ui/
│       ├── features/     # One folder per business capability
│       └── lib/          # The connection to the API
├── Makefile              # make test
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
uv run alembic upgrade head       # create or update the tables
uv run python -m app.seed         # add the demo users and batches, safe to repeat
uv run python -m app.demo_data    # optional: add example inspections, safe to repeat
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

The optional `app.demo_data` script also adds 16 example inspections, so the list and dashboard are
not empty. Their photos are realistic computer-generated pictures. The predictions are made up, and
shown with the provider "demo". In a new database, `BATCH-002` matches the assignment's worked
example.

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
images and can be asked for an answer in a fixed structure. In a small comparison (four calls each)
it was also faster and failed less often than the other model tried, `gemini-helium`.

**Cost:** nothing on the free tier. On the paid tier, about $0.0004 per photo, or $0.40 per 1,000.
That is based on one measured call (1,194 input and 26 output tokens) and
[Google's prices](https://ai.google.dev/gemini-api/docs/pricing) in December 2026: $0.30 per million
input tokens and $2.50 per million output tokens.

Create a key in [Google AI Studio](https://aistudio.google.com) and add it to the root `.env`:

```bash
GEMINI_API_KEY='your-key'
```

Without a key everything else still works, and photos can be classified manually. Set
`GEMINI_MODEL` to try another model. On the free tier, Google may use the photos to improve its
products and human reviewers may see them, so upload nothing confidential. Google's terms require
the paid tier to offer the app to users in the EEA, the UK or Switzerland.

The answer is validated against the defect taxonomy and never trusted as it is. If Google is
overloaded (503) the call is retried once. If the AI is slow, unavailable or gives an unusable
answer, the analysis is saved as failed with a reason, and the engineer classifies the photo
manually. Automated tests never call Google.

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

## Tests

After the setup above, one command runs every automated test, from the repository root:

```bash
make test
```

It starts the PostgreSQL container if needed, then runs the backend unit and integration tests and
the frontend tests. The integration tests use their own database, `<POSTGRES_DB>_test`, which they
recreate each time. Without `make`, run the three commands in the `Makefile`.

## Pre-commit checks

[pre-commit](https://pre-commit.com) runs these before every commit, and any failure blocks it:

| Check | Backend | Frontend |
|---|---|---|
| Unit tests | pytest | Vitest |
| Dependency scan | pip-audit | npm audit |
| Lint | Ruff | ESLint |
| Format check | Ruff | None |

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

## Architecture decisions

**A modular monolith.** One backend and one database, with a folder per capability: users, batches,
analyses, inspections and dashboard. Inspections depend on analyses, never the reverse. Separate
services would add deployment and consistency problems that this size does not justify.

**The AI's prediction and the engineer's decision are separate records.** An `ai_analyses` row is
saved before the engineer decides, and an inspection refers to it. An override therefore cannot
change the original prediction, and AI Acceptance Rate can always be recalculated. The cost is a
join in most queries.

**The backend decides what matters.** The client sends the analysis, batch, final defect type and
comments. The backend works out the inspector, the timestamp and whether the prediction was
overridden, and checks the role in the database on every request. Hiding "New inspection" from
supervisors is only a convenience.

**Database constraints protect the data.** Defect types are limited by CHECK constraints, and a
unique constraint allows one inspection per analysis. Two simultaneous submissions, or a retry after
a lost connection, cannot create a duplicate. Inspections cannot be edited, so nobody can silently
overwrite another engineer's work. The cost is that a mistake cannot be corrected in the application.

**The AI provider is isolated and never trusted.** Only `gemini.py` knows about Google. Its answer is
requested in a fixed structure and then validated again. An AI failure is a normal, saved outcome
that leads to manual classification, so an outage does not stop inspections.

**The AI call happens during the upload request.** The engineer needs the answer before continuing,
and it is limited to 30 seconds. No database connection is held meanwhile. A job queue would suit
high volumes, but adds a worker and polling.

**Pages load their data on the server.** Next.js server components call the API, so the browser needs
neither the API's address nor a data-fetching library. Filters and page numbers live in the address.
Only the interactive parts run in the browser. The cost is a round trip for each filter change.

**No repository layer.** Services use SQLAlchemy directly and own their transactions. Another layer
would mostly repeat SQLAlchemy.

## Known limitations

Shortcuts taken for this assignment:

- **No real authentication.** Anyone can act as either demo user. The role checks are real, but the
  identity is not proven.
- **Photos are on local disk**, in `backend/uploads/`, so several servers could not share them.
  Object storage would replace it.
- **Anyone with a photo's ID can open it**, without choosing a user.
- **Unused photos are kept.** If the engineer uploads a photo and never submits, the photo and its
  analysis stay.
- **An analysis can stay pending** if the server stops or the database fails during the AI call.
  Uploading the photo again creates a new analysis.
- **The same unit can be inspected twice** by uploading its photo again. Units have no serial number,
  so the application cannot tell.
- **Batches are read-only** and come from the seed script.
- **The AI's accuracy has not been measured.** It has only been tried on a few pictures.
  The confidence is the model's own estimate, not a calibrated probability.
- **No automated browser tests.** Frontend tests replace the backend with fakes. The complete flow
  was checked by hand-run browser scripts that are not in the repository.
