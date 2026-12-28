---
layout: home
title: Playwright Utils Python
hero:
  name: Playwright Utils Python
  text: API test utilities for Playwright Python and pytest
  tagline: Run API tests without a browser. Inspect recorded HTTP calls from local runs or CI, and repeat affected tests with burn-in.
  image:
    src: /logo.svg
    alt: Playwright Utils Python
  actions:
    - theme: brand
      text: Get Started
      link: /installation
    - theme: alt
      text: Why use Playwright?
      link: /#why-use-playwright
    - theme: alt
      text: View on GitHub
      link: https://github.com/muratkeremozcan/playwright-utils-python
features:
  - icon: 🔌
    title: API Request
    details: Send typed requests with operation descriptors, nested query parameters, and automatic retries.
    link: /api-request
  - icon: ✅
    title: Schema Validation
    details: Validate JSON Schema, Swagger 2.0, and OpenAPI 3.x responses with strict lookup and value assertions.
    link: /schema-validation
  - icon: 🔐
    title: Auth Session
    details: Cache and renew tokens per user and environment across pytest workers.
    link: /auth-session
  - icon: 🔄
    title: Recurse (Polling)
    details: Poll a command until its result satisfies a condition or passes an assertion.
    link: /recurse
  - icon: 📝
    title: Logging
    details: Write leveled messages, timed steps, and per-test log files.
    link: /log
  - icon: 🪝
    title: Webhook Testing
    details: Wait for typed payloads from WireMock, MockServer, Mockoon, or your own journal provider.
    link: /webhook
  - icon: 📁
    title: File Utils
    details: Read CSV, Excel, PDF, and ZIP exports from files or response bytes.
    link: /file-utils
  - icon: 🔥
    title: Burn-in Testing
    details: Select pytest modules affected by Git changes and repeat them locally or in CI.
    link: /burn-in
---

## Why use Playwright?

`APIRequestContext` sends HTTP requests directly from your pytest tests.
The API tests run without downloading a browser.

- Record HTTP requests and responses with request tracing and snapshots enabled in Playwright 1.60 or later.
  Save `trace.zip` with the logs and test report when CI fails, then open it in Trace Viewer to inspect the run. [API tracing](https://playwright.dev/python/docs/api/class-apirequestcontext#api-request-context-tracing) · [Trace Viewer](https://playwright.dev/python/docs/trace-viewer)
- The browser displays the trace or HTML report.
  An agent can inspect that evidence and capture screenshots with Playwright MCP or CLI. [Playwright MCP](https://github.com/microsoft/playwright-mcp) · [Playwright CLI](https://github.com/microsoft/playwright-cli)
- Use Playwright Utils for typed requests, strict OpenAPI checks, reusable logins and bounded waits for state changes or webhooks.
  Burn-in repeats tests affected by a Git change and fails if any repetition fails. [Burn-in](./burn-in.md)

## Chained schema validation

```python
from playwright_utils.api import api_request_context
from playwright_utils.schema import ValidateSchemaOptions

with api_request_context("https://api.example.com") as api:
    response = (
        api.get("/movies/42")
        .send()
        .validate_schema(
            "openapi.yml", ValidateSchemaOptions.at("/movies/42", "GET", 200, strict=True)
        )
    )
    assert response.ok
```
