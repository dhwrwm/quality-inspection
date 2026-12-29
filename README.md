# Quality Inspection

A Quality Engineer uploads a photo of a manufactured unit, sees an AI prediction of the defect, and
accepts or overrides it. Production Supervisors can view the inspections and the dashboard, but
cannot log inspections.

Built with Next.js, FastAPI and PostgreSQL. Photos are classified by Google Gemini.

## Setup

You need [uv](https://docs.astral.sh/uv/), Node.js 22.18+ or 24+, and Docker with Docker Compose.

### Database

From the repository root:

```bash
cp .env.example .env    # then set POSTGRES_PASSWORD, and GEMINI_API_KEY if you have one
docker compose up -d --wait db
```

PostgreSQL listens on `localhost:5433`, to avoid a local PostgreSQL on 5432.

### Backend

```bash
cd backend
uv sync
uv run alembic upgrade head       # create or update the tables
uv run python -m app.seed         # add the demo users and two batches
uv run python -m app.demo_data    # optional: add 16 example inspections
uv run uvicorn app.main:app --reload
```

The API runs at http://localhost:8000, with interactive documentation at `/docs`. Both scripts are
safe to repeat. The example predictions are made up and shown with the provider "demo". In a new
database, `BATCH-002` matches the assignment's worked example.

Some dummy photos are in `backend/app/demo_photos/`. `app.demo_data` uses them to populate the
example inspections, and you can also upload them yourself on the New inspection page.

### Frontend

In another terminal, from the repository root:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000 and switch roles in the header. If the API is not at
`http://127.0.0.1:8000`, set `API_URL`.

## Roles

The `X-User-Id` header selects a demo user, and the API looks up that user's role in the database.
The role switch in the frontend sets it for you. To call the API directly:

| Demo user                           | `X-User-Id`                            |
| ----------------------------------- | -------------------------------------- |
| Priya Singh, Quality Engineer       | `00000000-0000-4000-8000-000000000001` |
| Daniel Reyes, Production Supervisor | `00000000-0000-4000-8000-000000000002` |

A supervisor who uploads a photo or submits an inspection gets a 403 from the API.

## Vision AI

The model is Google's `gemini-3.5-flash-lite`. It has a free tier, accepts images and can be asked
for an answer in a fixed structure. In a small comparison (four calls each) it was also faster and
failed less often than `gemini-helium`.

Create a key in [Google AI Studio](https://aistudio.google.com) and set `GEMINI_API_KEY` in the root
`.env`. Without a key, photos can still be classified manually. Set `GEMINI_MODEL` to try another
model.

**Cost:** nothing on the free tier. On the paid tier, about $0.40 per 1,000 photos, based on one
measured call and [Google's prices](https://ai.google.dev/gemini-api/docs/pricing) in December 2026.

On the free tier, Google may use the photos to improve its products and human reviewers may see
them, so upload nothing confidential. Google's terms require the paid tier to offer the app to users
in the EEA, the UK or Switzerland.

Every answer is validated against the defect types. If Google is overloaded (503), the call is
retried once. If the AI is slow, unavailable or gives an unusable answer, the failure is saved and
the engineer classifies the photo manually.

## Dashboard figures

Figures use the engineer's final decision, for all inspections or one batch.

- **Defect Rate** is rejected ÷ total inspected.
- **AI Acceptance Rate** is accepted ÷ inspections that had an AI prediction. Failed AI calls are
  left out, because there was nothing to accept or override.

## Tests

After the setup, one command runs every test, from the repository root:

```bash
make test
```

It starts PostgreSQL if needed, then runs the backend unit and integration tests and the frontend
tests. Integration tests use a separate database, `<POSTGRES_DB>_test`, which they recreate each
time. No test calls Google. Without `make`, run the three commands in the `Makefile`.

## Pre-commit checks

[pre-commit](https://pre-commit.com) runs these before every commit, and any failure blocks it:

| Check           | Backend   | Frontend  |
| --------------- | --------- | --------- |
| Unit tests      | pytest    | Vitest    |
| Dependency scan | pip-audit | npm audit |
| Lint            | Ruff      | ESLint    |
| Format check    | Ruff      | None      |

The hooks are defined in `.pre-commit-config.yaml`. Git does not install hooks when cloning, so
install them once, after `uv sync` and `npm install`:

```bash
cd backend
uv run pre-commit install
```

To verify that the hook is active, make an empty commit and check that seven results are printed.
The second command removes that commit, and must only run if the first succeeded:

```bash
git commit --allow-empty -m "test hook" && git reset --soft HEAD~1
```

To run the checks without committing, run `uv run pre-commit run --all-files` from `backend/`. The
dependency scans need a network connection.

## Changing the database

After changing a model, generate a migration from `backend/`, review it, then apply it with
`uv run alembic upgrade head`. Import new models in `app/db/models.py`.

```bash
uv run alembic revision --autogenerate --rev-id 0004 -m "describe the change"
```

Alembic does not detect changes to CHECK constraints, including new defect types. Write those
migrations by hand.

## Architecture decisions

- **Modular monolith.** One backend with a folder per capability in `backend/app/modules/`. Separate
  services would add deployment and consistency problems that this size does not justify.
- **The AI's prediction and the engineer's decision are separate records.** The prediction is saved
  first and an inspection refers to it, so an override cannot change it. The cost is a join in most
  queries.
- **The backend decides what matters.** It works out the inspector, the timestamp and whether the
  prediction was overridden, and checks the role on every request.
- **Database constraints protect the data.** They limit the defect types and allow one inspection per
  analysis, even with simultaneous submissions. Inspections cannot be edited, so a mistake cannot be
  corrected in the application.
- **The AI provider is isolated.** Only `gemini.py` knows how to call Google.
- **The AI call happens during the upload request,** limited to 30 seconds and without holding a
  database connection. A job queue would suit high volumes, but adds a worker and polling.
- **Pages load their data on the server.** The browser never calls the API directly. The cost is a
  round trip for each filter change.

## Known limitations

- **No real authentication.** Anyone can act as either demo user, and anyone with a photo's ID can
  open it.
- **Photos are on local disk**, in `backend/uploads/`, so several servers could not share them.
- **Nothing is cleaned up.** Photos that are never submitted stay, and an analysis can stay pending
  if the server stops during the AI call.
- **The same unit can be inspected twice**, because units have no serial number.
- **Any engineer can submit another engineer's analysis**, which allows a handover. The inspection
  records who made the decision.
- **Batches are read-only** and come from the seed script.
- **The AI's accuracy has not been measured.** Its confidence is its own estimate, not a calibrated
  probability.
- **No automated browser tests.** Frontend tests replace the backend with fakes.
