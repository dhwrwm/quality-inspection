# Review instructions

AI-assisted manufacturing quality inspection app: Next.js frontend, FastAPI backend, PostgreSQL. A Quality Engineer uploads a photo, an AI model suggests a defect type, and the engineer accepts or overrides it. A Production Supervisor has read-only access.

## Flag as important

### Authorization

- A restriction enforced only in the UI.
- A role, inspector ID or override flag taken from the client.

### Data integrity

- Any path that changes an original AI prediction after the analysis completes.
- Model output saved without validation against `DefectType`.
- An inspection accepted for a pending analysis, or a second one for the same analysis.
- Wrong KPI denominators, or empty data that isn't handled. Failed analyses count in totals and defect rate, not in AI acceptance rate.

### Database and async

- A session shared between concurrent requests, or an engine created per request.
- A hidden commit in the session dependency.
- A schema change without a migration.

### Security

- Uploads accepted without type and size checks.
- Client filenames used as storage paths.
- Secrets, API keys or raw provider errors in responses or logs.

### Tests

- Tests weakened, skipped or removed to make a change pass.
- New validation, authorization or KPI logic without tests.

## Skip

- Formatting and lint issues that Ruff or ESLint already catch.
- Suggestions for microservices, CQRS, message brokers or generic repositories.
- The spoofable `X-User-Id` header. It is a documented demo limitation.

## Report

- Give the file, line and a concrete failure scenario.
- List at most five minor points.
