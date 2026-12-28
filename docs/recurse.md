# Recurse

Poll a command until its result satisfies a condition. The caller's thread runs
every command and predicate, so a Playwright context can stay on its owning
thread.

```python
from playwright_utils.recurse import RecurseOptions, recurse, recurse_until_asserted

job = recurse(
    lambda: api_request.get("/jobs/7").send().body,
    lambda body: body is not None and body["status"] == "done",
    RecurseOptions(timeout=10, interval=0.25, log="Waiting for job 7"),
)


def assert_complete(body):
    assert body["status"] == "done"
    assert body["error"] is None


recurse_until_asserted(lambda: read_job(7), assert_complete)
```

The first attempt is immediate. Default timeout and interval are 30 seconds and
1 second. A zero timeout allows one attempt. When less than one interval
remains, the final pause is shortened. An in-flight command can finish after
the deadline. Set a request timeout for slow calls.

`on_attempt` receives the result, iteration, elapsed time, timeout, and success
flag for each attempt. `post` runs once on success. Set `log_attempts=True`
to see the timing of each attempt.

`RecurseTimeoutError.last_value` holds the last value without printing it. An
assertion failure on the last attempt becomes the cause. Unexpected failures
raise `RecurseCommandError` or `RecursePredicateError` immediately.
