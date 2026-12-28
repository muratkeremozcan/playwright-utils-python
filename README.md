# Playwright Utils Python

API test utilities for Playwright Python and pytest. This port follows the
[Java library](https://github.com/muratkeremozcan/playwright-utils-java) and the
[original TypeScript project](https://github.com/seontechnologies/playwright-utils).

## Install

Install the package from PyPI.

```sh
pip install playwright-utils-python
```

To test a build from this checkout, install the generated wheel.

```sh
uv build
pip install dist/playwright_utils_python-0.1.0-py3-none-any.whl
```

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
