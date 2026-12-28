---
id: 1
type: "story"
title: "A change maps to the tests it affects"
parent: "epic-burn-in"
covers: ["E08-REQ-01", "E08-REQ-02", "E08-REQ-03", "E08-REQ-04", "E08-REQ-05", "E08-REQ-06", "E08-REQ-07"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: ["1.1"]
refined: true
hitl: false
risk: "medium"
---

# 8.1 A change maps to the tests it affects

A change maps to the tests it affects.

## Acceptance criteria

- **E08-REQ-01 Changed files**. The analyzer shall collect committed, staged, unstaged and untracked changes against the base branch.
- **E08-REQ-02 Transitive reach**. Follow Python import edges and resource references transitively to affected pytest modules.
- **E08-REQ-03 Changed test**. WHEN a test module changes, the analyzer shall select it.
- **E08-REQ-04 Skip patterns**. The analyzer shall ignore changed files that match a skip pattern.
- **E08-REQ-05 Sampling**. WHERE a percentage is configured, the analyzer shall select that share of the affected tests.
- **E08-REQ-06 Graph failure**. If a source cannot be parsed, warn and fall back to directly changed test files.
- **E08-REQ-07 Missing base**. IF the base branch does not exist, THEN the analyzer shall fail and name it.

## Verification

`tests/test_burnin.py` checks that one changed dependency selects exactly its two dependent tests in a five-test repository.

## Status

Implemented.
