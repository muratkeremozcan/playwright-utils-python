---
id: 2
type: "story"
title: "Pull requests and agents follow the same gates"
parent: "epic-project-foundation"
covers: ["E01-REQ-15", "E01-REQ-18", "E01-REQ-19", "E01-REQ-20", "E01-REQ-21"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: [1]
refined: true
hitl: false
risk: "low"
---

# 1.2 Pull requests and agents follow the same gates

Pull requests and agents follow the same checks.

## Acceptance criteria

- **E01-REQ-15 PR gate**. Each pull request runs formatting, lint, type checks, distribution build and library tests.
- **E01-REQ-18 Reports kept**. IF a CI check fails, THEN CI shall upload the test and lint reports.
- **E01-REQ-19 Secret scan**. CI shall scan each pull request for committed secrets.
- **E01-REQ-20 Agent boundaries**. AGENTS.md documents the API-only package and the maintainer-owned sample backend and application E2E scope.
- **E01-REQ-21 Dependency updates**. Dependabot covers uv, npm and GitHub Actions.

## Verification

`.github/workflows/pr.yml` runs the quality jobs, scans all PR commits for secrets and keeps failed reports. `actionlint` passes locally. A hosted pull request verifies red and green results.

## Status

Implemented locally. Hosted setup pending.
