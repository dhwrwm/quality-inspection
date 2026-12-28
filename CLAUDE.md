# Claude Code Instructions

AI-assisted manufacturing quality inspection application: a Next.js frontend in `frontend/`, a
FastAPI backend in `backend/`, and PostgreSQL.

The canonical engineering rules live in `AGENTS.md` at the repository root and are imported here.
Follow both files. Put shared engineering rules there, and only Claude Code workflow rules here.

@AGENTS.md

## Collaboration workflow

1. Work in small, reviewable steps.
2. Inspect the relevant existing code before implementing.
3. Explain the proposed approach before substantial changes.
4. Explain the architectural trade-offs.
5. Implement only the agreed scope.
6. Run the relevant tests and quality checks. Commands are in `README.md`.
7. Review the resulting changes.
8. Report failures honestly, including checks that were skipped.
9. Stop after completing the requested step and wait for approval.

## Making changes

- Never commit unless the user explicitly says "commit".
- Do not expand the scope of a task. Mention related problems instead of fixing them.
- Do not generate an entire feature when only a small step was requested.
- Read a file and its callers and tests before modifying it. Follow the patterns already there.
- Get agreement before adding a dependency, even one named in the `AGENTS.md` stack.

## Architectural decisions

- Explain what is proposed, why, the main alternative, and what the choice costs.
- Do not present an undecided matter as settled. Raise it and wait for a decision.
- If a request conflicts with `AGENTS.md`, point out the conflict before proceeding.
