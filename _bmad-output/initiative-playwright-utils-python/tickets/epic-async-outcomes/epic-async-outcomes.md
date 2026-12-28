---
type: epic
title: "Tests wait for events and webhooks"
parent: initiative-playwright-utils-python
covers: ["CAP-5"]
companions: [_bmad-output/initiative-playwright-utils-python/contracts.md]
refined: true
---

# Epic 5. Tests wait for events and webhooks

A test author waits for an eventual result without sleeps and sees why when it never arrives.

| Story | Outcome | Status |
| --- | --- | --- |
| [5.1](tickets/story-tests-poll-until-a-condition-holds.md) | Tests poll until a condition holds | Implemented |
| [5.2](tickets/story-tests-wait-for-the-webhook-they-expect.md) | Tests wait for the webhook they expect | Implemented |
| [5.3](tickets/story-webhook-tests-run-on-mockserver-and-mockoon.md) | Webhook tests run on MockServer and Mockoon | Implemented |

## Requirements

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
- **E05-REQ-23 MockServer**. The MockServer provider shall read received webhooks from MockServer's retrieve endpoint.
- **E05-REQ-24 Mockoon**. The Mockoon provider shall read received webhooks from Mockoon's admin log.
- **E05-REQ-25 Client-side filters**. Both providers shall filter by time, method and URL pattern.
- **E05-REQ-26 No delete by id**. WHEN asked to delete one webhook, both providers shall complete without an error.
- **E05-REQ-27 Log reset**. WHEN asked to reset, both providers shall clear received requests and keep configured stubs.
