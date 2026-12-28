---
type: epic
title: "Tests explain themselves through log"
parent: initiative-playwright-utils-python
covers: ["CAP-2"]
companions: [_bmad-output/initiative-playwright-utils-python/contracts.md]
refined: true
---

# Epic 2. Tests explain themselves through log

A test author reads what a test did, in order, from the console or from one file per test.

| Story | Outcome | Status |
| --- | --- | --- |
| [2.1](tickets/story-tests-log-leveled-messages-steps-and-files.md) | Tests log leveled messages, steps and files | Implemented |

## Requirements

- **E02-REQ-01 Levels**. The log utility shall offer info, step, success, warning, error and debug methods.
- **E02-REQ-02 Level filter**. WHILE a minimum level is configured, the log utility shall drop entries below it.
- **E02-REQ-03 Objects**. WHEN a caller logs an object, the log utility shall print it as formatted JSON.
- **E02-REQ-04 Per-test file**. WHERE file logging is enabled, the log utility shall write each test's entries to its own file.
- **E02-REQ-05 Consolidated file**. WHERE consolidated logging is enabled, the log utility shall write all entries to one file.
- **E02-REQ-06 Clean files**. The log utility shall strip color codes from file output.
- **E02-REQ-07 Worker label**. WHILE tests run in parallel, the log utility shall prefix each entry with its worker id.
- **E02-REQ-08 Per-call override**. WHEN a call passes options, the log utility shall apply them to that call only.
- **E02-REQ-09 Kill switches**. WHERE `SILENT`, `DISABLE_CONSOLE_LOGS` or `DISABLE_FILE_LOGS` is `true`, the log utility shall suppress the matching output.
- **E02-REQ-10 Step wrapper**. WHEN a caller wraps a function in a step, the wrapper shall return the function's result.
- **E02-REQ-11 Step failure**. IF a wrapped function throws, THEN the wrapper shall log the step name and rethrow the original exception.
