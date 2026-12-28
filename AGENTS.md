# Engineering Instructions

Canonical engineering rules for everyone, human or AI, working in this repository.
See `README.md` for setup and commands.

## Project context

An AI-assisted manufacturing quality inspection application, built as a Tech Lead take-home
assignment. It includes:

- Next.js frontend using React and TypeScript.
- FastAPI backend using Python.
- PostgreSQL database.
- External AI vision provider.
- Quality Engineer and Production Supervisor roles.
- Human-in-the-loop AI defect classification.

This describes the target. Check the code for what exists today.

## Engineering philosophy

Follow the principles used by mature engineering organisations:

- Separation of concerns.
- Explicit dependencies.
- Modular architecture.
- Strong data integrity.
- Testability.
- Maintainability.
- Security by default.
- Simplicity over unnecessary abstraction.

Prefer established framework conventions. Do not introduce complexity without a concrete
requirement.

## Architecture

- Use a modular monolith.
- Organise backend code around business capabilities.
- Separate HTTP handling, business logic, persistence and external integrations.
- Keep frontend code feature-oriented.
- Keep external AI provider details isolated from business logic.
- Avoid circular dependencies.

## Backend conventions

Stack: Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0, PostgreSQL, Alembic, Pytest, HTTPX
and Ruff. Dependencies are managed with uv.

- Follow SQLAlchemy 2.0 typed declarative conventions.
- Use `AsyncSession`. Never share an instance across concurrent requests.
- Keep transaction boundaries explicit.
- Use database constraints to enforce important invariants.

## Frontend conventions

Stack: Next.js App Router, React, TypeScript in strict mode, Tailwind CSS and shadcn/ui.

- Read `frontend/AGENTS.md` before writing frontend code. It covers the installed Next.js version.
- Keep components focused, and reusable where appropriate.
- Load data in server components. Use client components only where the user interacts.
- Use the design tokens in `globals.css` for colours, and shadcn components for form controls.
- Avoid unnecessary global state.
- Keep API communication separate from presentation components.

## Domain rules

- AI predictions and human decisions are separate records and concepts.
- Never overwrite the original AI prediction when a human overrides it.
- The backend derives the inspector identity and override status.
- Enforce role permissions on the backend.
- Inspections are immutable after submission. A unique constraint allows only one inspection per
  analysis.
- Never silently overwrite another engineer's changes.

## Testing

- Write tests for business rules and important edge cases.
- Test authorization and data integrity.
- Test concurrency behaviour.
- Mock external AI providers in ordinary unit tests.
- Use PostgreSQL integration tests for database-specific behaviour.
- Never weaken tests merely to make an implementation pass.

## Security

- Never commit secrets.
- Use environment-based configuration.
- Validate all external input.
- Never trust client-supplied roles or inspector identities. Exception: the `X-User-Id` header
  selects a demo user in place of real authentication. The role always comes from the database.
- Validate AI provider output before using it.

## Code quality

- Prefer straightforward, readable code.
- Avoid unnecessary generic base classes.
- Avoid generic repository frameworks.
- Avoid speculative abstractions.
- Avoid duplicate business logic.
- Do not introduce microservices, message brokers or distributed infrastructure without
  justification.
