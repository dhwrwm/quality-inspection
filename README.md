# Quality Inspection

AI-assisted manufacturing quality inspection application.

The repository currently contains the project bootstrap only.

## Structure

```text
quality-inspection/
├── backend/    # FastAPI application (Python 3.12+)
└── frontend/   # Next.js application (TypeScript, App Router, Tailwind CSS)
```

## Prerequisites

- Python 3.12+
- Node.js 20.9+ and npm

## Backend

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
uvicorn app.main:app --reload
```

The API runs at http://localhost:8000. Health check: http://localhost:8000/health.

No environment variables are required yet; `.env.example` is a placeholder.

Checks (with the virtual environment active):

```bash
pytest
ruff check .
ruff format --check .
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
