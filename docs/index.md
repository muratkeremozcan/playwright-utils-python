---
layout: home
title: Playwright Utils Python
hero:
  name: Playwright Utils Python
  text: API test utilities for Playwright
  tagline: Typed requests, contract assertions, reusable auth, and pytest fixtures.
  actions:
    - theme: brand
      text: Installation
      link: /installation
    - theme: alt
      text: API request
      link: /api-request
features:
  - title: Requests and contracts
    details: Retry transient errors, decode typed responses, and check them against JSON Schema or OpenAPI.
    link: /schema-validation
  - title: Async outcomes
    details: Poll a service or wait for a typed webhook from WireMock, MockServer, or Mockoon.
    link: /webhook
  - title: Test infrastructure
    details: Reuse auth state across workers, capture test logs, read downloaded files, and burn in affected tests.
    link: /burn-in
---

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
