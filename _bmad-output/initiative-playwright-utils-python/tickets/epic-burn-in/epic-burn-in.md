---
type: epic
title: "Changed tests are burned in before merge"
parent: initiative-playwright-utils-python
covers: ["CAP-8"]
companions: [_bmad-output/initiative-playwright-utils-python/contracts.md]
refined: true
---

# Epic 8. Changed tests are burned in before merge

A contributor catches a flaky test on the pull request that introduced it.

| Story | Outcome | Status |
| --- | --- | --- |
| [8.1](tickets/story-a-change-maps-to-the-tests-it-affects.md) | A change maps to the tests it affects | Implemented |
| [8.2](tickets/story-affected-tests-repeat-locally-and-in-ci.md) | Affected tests repeat locally and in CI | Implemented |

## Requirements

- **E08-REQ-01 Changed files**. The analyzer shall collect committed, staged, unstaged and untracked changes against the base branch.
- **E08-REQ-02 Transitive reach**. Follow Python import edges and resource references transitively to affected pytest modules.
- **E08-REQ-03 Changed test**. WHEN a test module changes, the analyzer shall select it.
- **E08-REQ-04 Skip patterns**. The analyzer shall ignore changed files that match a skip pattern.
- **E08-REQ-05 Sampling**. WHERE a percentage is configured, the analyzer shall select that share of the affected tests.
- **E08-REQ-06 Graph failure**. If a source cannot be parsed, warn and fall back to directly changed test files.
- **E08-REQ-07 Missing base**. IF the base branch does not exist, THEN the analyzer shall fail and name it.
- **E08-REQ-08 Repeat**. WHEN burn-in runs, the runner shall execute each selected test module three times by default.
- **E08-REQ-09 Fail on flake**. IF any repetition fails, THEN the runner shall exit non-zero.
- **E08-REQ-10 Nothing affected**. IF no test is affected, THEN the runner shall exit zero without starting tests.
- **E08-REQ-11 Config file**. The runner shall read patterns, repeats and percentage from a config file in `config/`.
- **E08-REQ-12 Shards**. WHERE a shard is given, the runner shall run a disjoint group balanced by test count.
- **E08-REQ-13 Bad shard**. IF a shard value is invalid, THEN the runner shall fail before any analysis.
- **E08-REQ-14 CI job**. WHEN a pull request opens, CI shall run burn-in against its base branch.
