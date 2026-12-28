---
id: 2
type: "story"
title: "Generated operations drive typed requests"
parent: "epic-api-request"
covers: ["E03-REQ-14", "E03-REQ-15", "E03-REQ-16", "E03-REQ-17", "E03-REQ-18", "E03-REQ-19"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: [1]
refined: true
hitl: false
risk: "low"
---

# 3.2 Generated operations drive typed requests

Generated operations drive typed requests.

## Acceptance criteria

- **E03-REQ-14 Operation call**. WHEN a caller passes an operation, the request utility shall take path, method and response type from it.
- **E03-REQ-15 Typed inputs**. Python static type checking rejects incompatible body and query arguments for a typed operation.
- **E03-REQ-16 Query serialization**. The request utility shall serialize nested query values in bracket notation.
- **E03-REQ-17 Empty query values**. The request utility shall omit null query values.
- **E03-REQ-18 Raw parameters**. IF raw parameters and the typed query share a key, THEN the request utility shall send the raw parameter.
- **E03-REQ-19 Shared options**. The request utility shall apply retry, timeout and headers to operation calls.

## Verification

`tests/test_api.py` verifies nested query encoding, overrides, typed results, and mypy errors for incompatible operation inputs.

## Status

Implemented.
