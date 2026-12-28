---
type: epic
title: "Tests call APIs in one typed line"
parent: initiative-playwright-utils-python
covers: ["CAP-3"]
companions: [_bmad-output/initiative-playwright-utils-python/contracts.md]
refined: true
---

# Epic 3. Tests call APIs in one typed line

A test author sends a request and gets a status and typed body from one fluent call.

| Story | Outcome | Status |
| --- | --- | --- |
| [3.1](tickets/story-tests-send-typed-requests-with-automatic-retry.md) | Tests send typed requests with automatic retry | Implemented |
| [3.2](tickets/story-generated-operations-drive-typed-requests.md) | Generated operations drive typed requests | Implemented |

## Requirements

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
- **E03-REQ-14 Operation call**. WHEN a caller passes an operation, the request utility shall take path, method and response type from it.
- **E03-REQ-15 Typed inputs**. Python static type checking rejects incompatible body and query arguments for a typed operation.
- **E03-REQ-16 Query serialization**. The request utility shall serialize nested query values in bracket notation.
- **E03-REQ-17 Empty query values**. The request utility shall omit null query values.
- **E03-REQ-18 Raw parameters**. IF raw parameters and the typed query share a key, THEN the request utility shall send the raw parameter.
- **E03-REQ-19 Shared options**. The request utility shall apply retry, timeout and headers to operation calls.
