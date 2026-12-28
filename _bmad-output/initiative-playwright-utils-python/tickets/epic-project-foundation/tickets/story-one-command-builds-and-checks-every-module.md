---
id: 1
type: "story"
title: "One command builds and checks every module"
parent: "epic-project-foundation"
covers: ["E01-REQ-01", "E01-REQ-02", "E01-REQ-04", "E01-REQ-05", "E01-REQ-06", "E01-REQ-07", "E01-REQ-08", "E01-REQ-09", "E01-REQ-10", "E01-REQ-11", "E01-REQ-12", "E01-REQ-13"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: []
refined: true
hitl: false
risk: "high"
---

# 1.1 One command builds and checks every module

Tests and quality checks run from a clean Python checkout.

## Acceptance criteria

- **E01-REQ-01 Module layout**. The Python repo contains a src-layout library, library tests, a distribution consumer, and docs.
- **E01-REQ-02 Practice-repo commands**. The Makefile exposes the checks and build entry points listed in contracts.md.
- **E01-REQ-04 Formatting gate**. Ruff format check fails when Python formatting differs from the repository rules.
- **E01-REQ-05 Static analysis gate**. Ruff and mypy failures make the lint target fail.
- **E01-REQ-06 Offline style rules**. The build shall read all lint configuration from files in the repo.
- **E01-REQ-07 Pre-commit hook**. The installed Git hook runs the complete local gate before accepting a commit.
- **E01-REQ-08 Python toolchain**. The package supports Python 3.11 and newer. CI checks the minimum and a current supported interpreter.
- **E01-REQ-09 Pinned dependencies**. uv.lock pins Python dependencies for development and CI.
- **E01-REQ-10 Internal logger seam**. The shared logger defaults to console output and serves all library features.
- **E01-REQ-11 Request context seam**. Each thread owns its Playwright runtime. Composed fixtures open independent API request contexts.
- **E01-REQ-12 Base URL resolution**. The runtime uses the pytest base URL configuration followed by BASE_URL.
- **E01-REQ-13 No browser download**. The build shall run all library checks without downloading a browser.

## Verification

`make check` verifies formatting, lint, typing, library tests, distributions, consumer and docs.

## Status

Implemented.
