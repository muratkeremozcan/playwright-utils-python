# Webhooks

Create a registry before an action sends a webhook. It records the ids already
in the journal and waits only for later arrivals, using the server's clock to
order them.

```python
from dataclasses import dataclass

from playwright_utils.webhook import (
    CleanupStrategy,
    WebhookRegistry,
    WebhookRegistryOptions,
    WebhookTemplate,
    WireMockWebhookProvider,
)


@dataclass
class MovieEvent:
    event: str
    movie_id: int


template = WebhookTemplate("movie.created", MovieEvent).match_field("movie_id", 7)
provider = WireMockWebhookProvider(api_request, "http://localhost:8080")
options = WebhookRegistryOptions(cleanup=CleanupStrategy.MATCHED_ONLY)
with WebhookRegistry(provider, options) as registry:
    create_movie(7)
    webhook = registry.wait_for(template)
    assert webhook.body.event == "movie.created"
```

`match_field` accepts dot-separated object keys and array indexes.
`match_partial` checks a partial JSON value. `match_predicate` works on the
typed body. Each method returns a new template. Use a unique test id in templates
when tests share a mock server.

`wait_for_count(template, n)` returns the oldest `n` matches. Use
`received(WebhookFilter(method="POST", url_pattern="/webhooks"))` for a
snapshot. `WebhookTimeoutError` includes expected matchers, counts, and up to
ten recent deliveries. Diagnostic bodies may contain sensitive test data.
The registry defaults to a 30-second timeout and a 1-second polling interval.

| Provider | Journal | Cleanup |
| --- | --- | --- |
| `WireMockWebhookProvider` | `GET /__admin/requests` | Reset the journal or delete matched entries |
| `MockServerWebhookProvider` | `PUT /mockserver/retrieve?type=REQUESTS&format=LOG_ENTRIES` | Clear log while keeping expectations |
| `MockoonWebhookProvider` | `GET /mockoon-admin/logs` | Purge log while keeping routes |

Use `MATCHED_ONLY` when sharing a server across tests. MockServer and Mockoon
leave entries in place with this strategy. Increase their journal size for
parallel runs. Mockoon's current versions require the same admin token passed to
its CLI and `MockoonWebhookProvider(..., admin_token=token)`. Legacy entries
without ids receive derived ids. Concurrent arrivals with an identical
millisecond and payload can be ambiguous when an identical entry is evicted
between reads.

For pytest, override `webhook_provider` to return a factory that takes an
`ApiRequest`. Override `webhook_options` for timeouts and cleanup. Tests take
the `webhooks` fixture. The fixture creates its own API context and runs journal
cleanup at teardown.
