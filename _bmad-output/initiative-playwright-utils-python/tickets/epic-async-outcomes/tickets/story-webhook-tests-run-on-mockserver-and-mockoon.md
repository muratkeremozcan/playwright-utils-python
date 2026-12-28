---
id: 3
type: "story"
title: "Webhook tests run on MockServer and Mockoon"
parent: "epic-async-outcomes"
covers: ["E05-REQ-23", "E05-REQ-24", "E05-REQ-25", "E05-REQ-26", "E05-REQ-27"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: [2]
refined: true
hitl: false
risk: "low"
---

# 5.3 Webhook tests run on MockServer and Mockoon

Webhook tests run on MockServer and Mockoon.

## Acceptance criteria

- **E05-REQ-23 MockServer**. The MockServer provider shall read received webhooks from MockServer's retrieve endpoint.
- **E05-REQ-24 Mockoon**. The Mockoon provider shall read received webhooks from Mockoon's admin log.
- **E05-REQ-25 Client-side filters**. Both providers shall filter by time, method and URL pattern.
- **E05-REQ-26 No delete by id**. WHEN asked to delete one webhook, both providers shall complete without an error.
- **E05-REQ-27 Log reset**. WHEN asked to reset, both providers shall clear received requests and keep configured stubs.

## Verification

`make test-docker` verifies both providers against two server versions each.

## Status

Implemented.
