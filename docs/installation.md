# Installation

The library needs Python 3.11 or newer. API requests start a Playwright driver
without launching a browser or downloading browser binaries.

## From PyPI

```sh
pip install playwright-utils-python
pip install 'playwright-utils-python[schema,files,pytest]'
```

## From a checkout

```sh
uv build
pip install dist/playwright_utils_python-0.1.0-py3-none-any.whl
pip install 'dist/playwright_utils_python-0.1.0-py3-none-any.whl[schema,files,pytest]'
```

The project uses `playwright-utils-python` as the distribution name and
`playwright_utils` as the import name. The [release guide](./releasing.md)
describes publishing to PyPI.

| Extra | Features |
| --- | --- |
| `schema` | JSON Schema and JSON/YAML OpenAPI validation |
| `files` | XLSX and PDF readers. CSV and ZIP use the standard library |
| `pytest` | Request, auth, webhook, schema and logging fixtures |

## Pytest fixtures

Pytest discovers the installed plugin automatically. Use the fixtures as
parameters and override the provider fixtures in your `conftest.py`.

```ini
[pytest]
playwright_utils_base_url = https://api.example.com
```

| Fixture | Value |
| --- | --- |
| `api_request` | Fresh Playwright API context owned by the test |
| `schema_validator` | Stateless validator for bodies already in memory |
| `auth_token`, `auth_token_for` | Token for one user, or a function to look up several users |
| `webhooks` | Registry around your `webhook_provider` factory |
| `test_log` | Shared logger with the active test recorded in its context |

An explicit URL supplied in a request or an auth session takes precedence over
the pytest base URL. Set `BASE_URL` to provide the environment fallback.

Run `make check` in a development checkout for the locked dependency and
distribution checks. Use `make test-docker` for the real webhook provider tests.
