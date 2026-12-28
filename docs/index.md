---
layout: home
title: Playwright Utils Python
hero:
  name: Playwright Utils Python
  text: API test utilities for Playwright Python and pytest
  tagline: Reproduce browser failures with Playwright, open traces from CI, and use Playwright Utils to check API contracts and repeat affected tests.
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
  With Playwright 1.60 or later, you can enable HTTP tracing on a standalone request context. [Schema validation](./schema-validation.md) · [Logging](./log.md) · [API tracing](https://playwright.dev/python/docs/api/class-apirequestcontext#api-request-context-tracing)
- Run burn-in alongside your regular suite in CI.
  It repeats tests affected by a Git change and fails the check if any repetition fails. [Burn-in](./burn-in.md)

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
