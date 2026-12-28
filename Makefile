.DEFAULT_GOAL := check

.PHONY: sync format lint fix test test-docker build docs consumer check precommit burn-in

BASE ?= main

sync:
	uv sync --locked --all-extras --dev

format:
	uv run --no-sync ruff format --check .

lint:
	uv run --no-sync ruff check .
	uv run --no-sync mypy

fix:
	uv run --no-sync ruff check --fix .
	uv run --no-sync ruff format .

test:
	uv run --no-sync pytest -m "not docker" --junitxml=build/test-results/pytest.xml

test-docker:
	uv run --no-sync pytest -m docker --junitxml=build/test-results/docker.xml

build:
	uv build --out-dir dist
	uv run --no-sync twine check --strict dist/*

docs:
	npm --prefix docs ci
	npm --prefix docs run build

consumer: build
	uv run --no-sync python consumer-test/check.py dist

check: sync
	$(MAKE) precommit

precommit: format lint test consumer docs

burn-in:
	uv run --no-sync playwright-utils-burn-in --base "$(BASE)" $(if $(REPEAT),--repeat "$(REPEAT)") $(if $(SHARD),--shard "$(SHARD)") $(if $(filter true,$(LIST)),--list)
