# The fixed command names from CLAUDE.md. `up` and `test` use the Neon database named in .env.
.PHONY: up check test seed e2e evals

# `up` serves web/dist. After a change to the page, run `cd web && npm run build` first.
up:
	uv run --env-file .env uvicorn api.main:app --port 8000

# Every change, a few seconds, no database: the database tests skip themselves with DATABASE_URL unset.
check:
	uv run ruff check api e2e
	uv run ruff format --check api e2e
	uv run mypy
	env -u DATABASE_URL uv run pytest -q
	cd web && npm run build

# The whole suite on the database in .env. About 50 minutes, so CI runs it, not you.
test:
	uv run ruff check api e2e
	uv run ruff format --check api e2e
	uv run mypy
	uv run --env-file .env pytest
	cd web && npm run build

seed:
	uv run --env-file .env python -m api.tables.seed ../evals/datasets/ocean

# Empties the database named in .env, so it refuses to run on one that holds tables unless E2E_WIPE=1.
e2e:
	cd web && npm run build
	uv run --env-file .env pytest e2e -q

# The live model, about 16 asks. Costs a few dollars and empties the database named in .env.
# `make evals ARGS=--replay` proves the scoring on the reference note and calls no model.
evals:
	uv run --env-file .env python ../evals/run_evals.py $(ARGS)
