# The fixed command names from CLAUDE.md. `up` and `test` use the Neon database named in .env.
.PHONY: up test seed e2e evals

up:
	uv run --env-file .env uvicorn api.main:app --port 8000

test:
	uv run ruff check api
	uv run ruff format --check api
	uv run mypy
	uv run --env-file .env pytest

seed:
	@echo "make seed arrives in M1, with the tables." && exit 1

e2e:
	@echo "make e2e arrives in M5, with replay mode." && exit 1

evals:
	@echo "make evals arrives in M5." && exit 1
