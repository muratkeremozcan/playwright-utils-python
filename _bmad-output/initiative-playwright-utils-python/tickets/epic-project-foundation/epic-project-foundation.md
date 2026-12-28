---
type: epic
title: "The repo builds and checks the Python library"
parent: initiative-playwright-utils-python
covers: ["CAP-1"]
companions: [_bmad-output/initiative-playwright-utils-python/contracts.md]
refined: true
---

# Epic 1. The repo builds and checks the Python library

A contributor can build, validate and review the Python project from a clean checkout.

| Story | Outcome | Status |
| --- | --- | --- |
| [1.1](tickets/story-one-command-builds-and-checks-every-module.md) | One command builds and checks every module | Implemented |
| [1.2](tickets/story-pull-requests-and-agents-follow-the-same-gates.md) | Pull requests and agents follow the same gates | Implemented locally. Hosted setup pending |
| [1.3](tickets/story-a-single-pr-gate-reports-the-required-verdict.md) | A single PR gate reports the required verdict | Implemented locally. Hosted setup pending |

## Requirements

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
- **E01-REQ-15 PR gate**. Each pull request runs formatting, lint, type checks, distribution build and library tests.
- **E01-REQ-18 Reports kept**. IF a CI check fails, THEN CI shall upload the test and lint reports.
- **E01-REQ-19 Secret scan**. CI shall scan each pull request for committed secrets.
- **E01-REQ-20 Agent boundaries**. AGENTS.md documents the API-only package and the maintainer-owned sample backend and application E2E scope.
- **E01-REQ-21 Dependency updates**. Dependabot covers uv, npm and GitHub Actions.
- **E01-REQ-22 Verdict**. Publish one gate status for the pull request head across relevant workflow runs.
- **E01-REQ-23 Required status**. Document the hosted setup and how to mark the gate status required.
