# Playwright Utils Python

API test utilities for Playwright Python and pytest. This port follows the
[Java library](https://github.com/muratkeremozcan/playwright-utils-java) and the
[original TypeScript project](https://github.com/seontechnologies/playwright-utils).

## Why use Playwright?

Keep pytest as your test runner.
Use Playwright for browser and API tests, with Playwright Utils for API checks and shared setup through pytest fixtures.

- Reproduce a browser failure against a running app with Playwright MCP or Playwright CLI.
  An agent can follow the steps and inspect the page, console and requests. [Playwright MCP](https://github.com/microsoft/playwright-mcp) · [Playwright CLI](https://github.com/microsoft/playwright-cli)
- Save screenshots and traces from failed browser tests in CI.
  Step through the recorded actions in Trace Viewer and inspect the captured page states and network calls. [Trace Viewer](https://playwright.dev/python/docs/trace-viewer) · [CI setup](https://playwright.dev/python/docs/ci)
- Create test data through the API, exercise the browser, then check what the server saved.
  Use the browser context’s request client when both sides need the same cookies.
  API-only tests can use a standalone request context without downloading a browser. [API testing](https://playwright.dev/python/docs/api-testing)
- Give each browser test its own context and let Playwright wait for elements to be ready.
  Run critical flows on Chromium, Firefox and WebKit. [Auto-waiting](https://playwright.dev/python/docs/actionability) · [Browsers](https://playwright.dev/python/docs/browsers)
- See which response field broke the contract with strict OpenAPI validation.
  Follow the request in per-test logs.
  Poll for a state change or wait for a matching webhook.
  With Playwright 1.60 or later, you can enable HTTP tracing on a standalone request context. [Schema validation](docs/schema-validation.md) · [Logging](docs/log.md) · [API tracing](https://playwright.dev/python/docs/api/class-apirequestcontext#api-request-context-tracing)
- Run burn-in alongside your regular suite in CI.
  It repeats tests affected by a Git change and fails the check if any repetition fails. [Burn-in](docs/burn-in.md)

## Install

Add the library to an existing uv project and run pytest.

```sh
uv add --dev 'playwright-utils-python[pytest]'
uv run pytest
```

Install the core library with pip.

```sh
pip install playwright-utils-python
```

Try the burn-in command with uvx.

```sh
uvx --from 'playwright-utils-python[pytest]' playwright-utils-burn-in --help
```

See the [installation guide](docs/installation.md) for extras and local wheel
installs, and the [burn-in guide](docs/burn-in.md) for running affected tests.

Requires Python 3.11 or newer. API requests use Playwright's request context and
need no browser binaries. Install the `schema`, `files` and `pytest` extras
for schema validation, XLSX/PDF reading and pytest fixtures.

## Send an API request

The example expects `base_url` to point to a service whose `/health` endpoint
returns a JSON object with `status: "ready"`.

<!-- consumer-check -->
```python
from playwright.sync_api import sync_playwright

from playwright_utils.api import ApiRequest

with sync_playwright() as playwright:
    context = playwright.request.new_context()
    try:
        response = ApiRequest(context).get(f"{base_url}/health").send()
        assert response.status == 200
        assert response.body == {"status": "ready"}
    finally:
        context.dispose()
```

## Utilities

| Utility | Capabilities |
| --- | --- |
| [API request](docs/api-request.md) | Fluent requests, typed OpenAPI operation descriptors, retries and detached responses |
| [Schema validation](docs/schema-validation.md) | JSON Schema, OpenAPI response validation and shape assertions |
| [Auth session](docs/auth-session.md) | Per-user and per-environment token reuse across test processes |
| [Recurse](docs/recurse.md) | Poll a command until a condition or assertion passes |
| [Logging](docs/log.md) | Leveled console messages, steps and per-test files |
| [Webhooks](docs/webhook.md) | Typed waits and journal cleanup for WireMock, MockServer and Mockoon |
| [File readers](docs/file-utils.md) | Read CSV, XLSX, PDF and ZIP exports |
| [Burn-in](docs/burn-in.md) | Find and repeat pytest tests affected by a Git change |

## Contribute

`make check` installs the locked tools, checks formatting and types, runs
the library tests, builds the distributions, verifies the README from an isolated
install and builds the docs. Run `make fix` to apply formatting. Run
`make test-docker` for the provider compatibility tests.

`./scripts/setup-hooks.sh` installs the local pre-commit gate.
`npm --prefix docs ci` and `npm --prefix docs run dev` start the docs site.

The [Python stories](_bmad-output/initiative-playwright-utils-python/initiative-playwright-utils-python.md)
track the Java story IDs and the release infrastructure.

## Release

See the [release and repository setup guide](docs/releasing.md) for PyPI Trusted
Publishing, GitHub Pages and the required PR gate.
