.PHONY: test

# Every automated test: backend unit and integration tests, then the frontend tests.
test:
	docker compose up -d --wait db
	cd backend && uv run pytest -m ""
	cd frontend && npm test
