---
id: 2
type: "story"
title: "Affected tests repeat locally and in CI"
parent: "epic-burn-in"
covers: ["E08-REQ-08", "E08-REQ-09", "E08-REQ-10", "E08-REQ-11", "E08-REQ-12", "E08-REQ-13", "E08-REQ-14"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: [1]
refined: true
hitl: false
risk: "medium"
---

# 8.2 Affected tests repeat locally and in CI

Affected tests repeat locally and in CI.

## Acceptance criteria

- **E08-REQ-08 Repeat**. WHEN burn-in runs, the runner shall execute each selected test module three times by default.
- **E08-REQ-09 Fail on flake**. IF any repetition fails, THEN the runner shall exit non-zero.
- **E08-REQ-10 Nothing affected**. IF no test is affected, THEN the runner shall exit zero without starting tests.
- **E08-REQ-11 Config file**. The runner shall read patterns, repeats and percentage from a config file in `config/`.
- **E08-REQ-12 Shards**. WHERE a shard is given, the runner shall run a disjoint group balanced by test count.
- **E08-REQ-13 Bad shard**. IF a shard value is invalid, THEN the runner shall fail before any analysis.
- **E08-REQ-14 CI job**. WHEN a pull request opens, CI shall run burn-in against its base branch.

## Verification

`tests/test_burnin.py` checks that the third run still happens after the second fails, outputs history, and creates disjoint shards.

## Status

Implemented.
