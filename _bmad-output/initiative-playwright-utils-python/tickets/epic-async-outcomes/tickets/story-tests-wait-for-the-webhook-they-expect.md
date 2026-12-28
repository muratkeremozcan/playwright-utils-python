---
id: 2
type: "story"
title: "Tests wait for the webhook they expect"
parent: "epic-async-outcomes"
covers: ["E05-REQ-11", "E05-REQ-12", "E05-REQ-13", "E05-REQ-14", "E05-REQ-15", "E05-REQ-16", "E05-REQ-17", "E05-REQ-18", "E05-REQ-19", "E05-REQ-20", "E05-REQ-21", "E05-REQ-22"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: [1, "3.1"]
refined: true
hitl: false
risk: "medium"
---

# 5.2 Tests wait for the webhook they expect

Tests wait for the webhook they expect.

## Acceptance criteria

- **E05-REQ-11 Template matchers**. The template builder shall support field, partial and predicate matchers that must all pass.
- **E05-REQ-12 Partial arrays**. The partial matcher shall require arrays of equal length.
- **E05-REQ-13 Independent copies**. Each matcher call returns an independent template, so a caller can reuse the base template.
- **E05-REQ-14 Wait for one**. WHEN a matching webhook arrives, the registry shall return it with a typed body.
- **E05-REQ-15 Wait for several**. WHEN the requested number of matches arrives, the registry shall return exactly that many.
- **E05-REQ-16 Current test only**. The registry shall ignore webhooks received before it was created.
- **E05-REQ-17 Timeout report**. IF no match arrives in time, THEN the registry shall throw `WebhookTimeoutError` with matchers and the last ten webhooks.
- **E05-REQ-18 Broken payloads**. IF a received body is not JSON, THEN the timeout report shall include its raw text.
- **E05-REQ-19 Matched-only cleanup**. WHERE matched-only cleanup is set, the registry shall delete only the webhooks it matched.
- **E05-REQ-20 Full reset**. The registry shall reset the whole journal by default after each test.
- **E05-REQ-21 Cleanup failure**. IF cleanup fails, THEN the pytest plugin shall log a warning and keep the test result.
- **E05-REQ-22 Provider injection**. The pytest webhooks fixture creates a registry using an overridable provider factory and cleans it up at teardown.

## Verification

`tests/test_webhook.py` and `tests/test_fixtures.py` verify typed waits, baseline, filters, timeout diagnostics and cleanup.

## Status

Implemented.
