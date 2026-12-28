---
id: 1
type: "story"
title: "Tests send typed requests with automatic retry"
parent: "epic-api-request"
covers: ["E03-REQ-01", "E03-REQ-02", "E03-REQ-03", "E03-REQ-04", "E03-REQ-05", "E03-REQ-06", "E03-REQ-07", "E03-REQ-08", "E03-REQ-09", "E03-REQ-10", "E03-REQ-11", "E03-REQ-12", "E03-REQ-13"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: ["1.1"]
refined: true
hitl: false
risk: "medium"
---

# 3.1 Tests send typed requests with automatic retry

Tests send typed requests with automatic retry.

## Acceptance criteria

- **E03-REQ-01 Methods**. The request utility shall support GET, POST, PUT, PATCH, DELETE and HEAD.
- **E03-REQ-02 Typed body**. WHEN a caller names a response type, the request utility shall return the status and body as that type.
- **E03-REQ-03 URL resolution**. The request utility shall prefer the explicit base URL, then the configured base URL, then the raw path.
- **E03-REQ-04 Slash handling**. The request utility shall join base URL and path with exactly one slash.
- **E03-REQ-05 Body parsing**. The request utility shall parse JSON as JSON and `text/*` as text.
- **E03-REQ-06 Unreadable body**. IF a response is neither JSON nor text, or fails to parse, THEN the request utility shall return a null body.
- **E03-REQ-07 Default retry**. IF a response is 500, 502, 503 or 504, THEN the request utility shall retry up to three times with exponential backoff.
- **E03-REQ-08 Client errors**. IF a response is 4xx, THEN the request utility shall return it without a retry.
- **E03-REQ-09 Retries exhausted**. IF the last retry still returns a retryable status, THEN the request utility shall return that response.
- **E03-REQ-10 Connection failure**. IF the connection fails on every attempt, THEN the request utility shall throw `ApiNetworkError` with the original cause.
- **E03-REQ-11 Retry control**. WHERE retries are set to zero, the request utility shall send the request once.
- **E03-REQ-12 Timeout**. WHEN a call sets a timeout, the request utility shall apply it to that request.
- **E03-REQ-13 Injected parameter**. The pytest api_request fixture supplies a fresh request utility and disposes its context at teardown.

## Verification

`tests/test_api.py` sends requests through Playwright to a loopback stub returning 503, 503 and 200, and checks a typed body.

## Status

Implemented.
