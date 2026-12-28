# API request

Use a managed browserless context or wrap your own Playwright
`APIRequestContext` in `ApiRequest(context, base_url)`. Managed contexts
dispose themselves. Use each context on the thread that created it.

```python
from dataclasses import dataclass

from playwright_utils.api import ApiOperation, ApiRetryConfig, api_request_context


@dataclass
class User:
    id: int
    name: str


@dataclass
class Query:
    page: int
    filter: dict[str, list[str]]


def list_users() -> ApiOperation[list[User], None, Query]:
    return ApiOperation("GET", "/users", list[User])


with api_request_context("https://api.example.com") as api:
    response = (
        api.operation(list_users())
        .query(Query(1, {"tags": ["maintainer", "tester"]}))
        .param("sort", "name")
        .retry(ApiRetryConfig(max_retries=2))
        .send()
    )
    assert response.ok
```

`ApiOperation[Response, Body, Query]` works with generated descriptors and
handwritten descriptors. Type checkers enforce the body and query inputs. Use
`None` for an endpoint without a body or query. Each call can also supply a
response type using `send(User)` or `send(list[User])`.

| Builder option | Behavior |
| --- | --- |
| `get`, `post`, `put`, `patch`, `delete`, `head` | Start a request |
| `base_url(url)` | Override the configured base URL for this call |
| `header(name, value)`, `headers(mapping)` | Merge case-insensitive headers. The last value wins |
| `query(mapping_or_object)` | Encode nested fields such as `filter[tags][0]`. Null fields are skipped |
| `param(name, value)`, `params(mapping)` | Supply raw query fields. They win over typed values |
| `body(value)` | Encode objects as JSON. Strings and bytes are sent unchanged |
| `timeout(seconds)` | Limit each attempt. Zero disables the timeout |
| `retry(config)` | Set the retry budget and delay |
| `log_step(enabled)` | Control step logging for this call |

An explicit base URL takes precedence over the client base URL. The client joins
the chosen base URL and path with one slash. Without either base, Playwright
receives the path unchanged and resolves it against any context base URL.

JSON and `+json` responses decode to Python values or the requested type.
Text responses decode to strings. Missing, binary, or incompatible bodies give
`None`, with original bytes in `response.raw_body`. The response also exposes
`status`, `ok`, and `headers`. See
[contract validation](./schema-validation.md) for the chained assertion.

Three retries are allowed by default on connection failures and HTTP 500, 502,
503, or 504. Delay starts at 0.1 seconds, doubles to a 5-second cap, and has
optional jitter. The last HTTP response is returned when the budget runs out.
Exhausted transport errors raise `ApiNetworkError` with the Playwright error
as the cause. Playwright's diagnostic can contain request headers. Use
`ApiRetryConfig.none()` when a request must be sent once.

In pytest, request the `api_request` fixture to get an isolated context.
