---
id: 1
type: "story"
title: "Tests poll until a condition holds"
parent: "epic-async-outcomes"
covers: ["E05-REQ-01", "E05-REQ-02", "E05-REQ-03", "E05-REQ-04", "E05-REQ-05", "E05-REQ-06", "E05-REQ-07", "E05-REQ-08", "E05-REQ-09", "E05-REQ-10"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: ["1.1"]
refined: true
hitl: false
risk: "medium"
---

# 5.1 Tests poll until a condition holds

Tests poll until a condition holds.

## Acceptance criteria

- **E05-REQ-01 Predicate polling**. WHEN the predicate returns true, `recurse` shall return the command's value.
- **E05-REQ-02 Assertion polling**. WHEN the assertion block completes without throwing, `recurse_until_asserted` shall return the command's value.
- **E05-REQ-03 Assertion retry**. IF the assertion block throws an `AssertionError`, THEN `recurse_until_asserted` shall retry until the timeout.
- **E05-REQ-04 Defaults**. The polling utility shall default to a 30-second timeout and a 1-second interval.
- **E05-REQ-05 Timeout**. IF the timeout passes, THEN the polling utility shall throw `RecurseTimeoutError` with timeout, iterations and last value.
- **E05-REQ-06 Assertion cause**. IF assertion polling times out, THEN `RecurseTimeoutError` shall carry the last `AssertionError` as its cause.
- **E05-REQ-07 Command failure**. IF the command throws, THEN the polling utility shall stop with `RecurseCommandError` naming the iteration.
- **E05-REQ-08 Predicate failure**. IF the predicate throws anything except `AssertionError`, THEN the polling utility shall stop with `RecursePredicateError`.
- **E05-REQ-09 Progress log**. WHERE a log message is set, the polling utility shall log it at start and success.
- **E05-REQ-10 Post callback**. WHEN polling succeeds, the polling utility shall call the post callback with value, iteration and elapsed time.

## Verification

`tests/test_recurse_log.py` checks attempts, callbacks, timeout state and the last assertion cause.

## Status

Implemented.
