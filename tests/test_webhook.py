from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from playwright_utils.api import api_request_context
from playwright_utils.webhook import (
    CleanupStrategy,
    MockoonWebhookProvider,
    MockServerWebhookProvider,
    WebhookFilter,
    WebhookProviderError,
    WebhookRegistry,
    WebhookRegistryOptions,
    WebhookTemplate,
    WebhookTimeoutError,
    WireMockWebhookProvider,
)


@dataclass
class Event:
    id: int


def _logged(id, body, timestamp=1000):
    return {
        "id": id,
        "request": {
            "absoluteUrl": "https://stub.test/webhooks",
            "method": "POST",
            "loggedDate": timestamp,
            "headers": {"x-test": ["one", "two"]},
            "body": body,
        },
    }


def test_wiremock_registry_baseline_typed_wait_filters_and_cleanup(http_stub):
    base, calls, replies = http_stub
    old = _logged("old", '{"id": 7}')
    other = _logged("other", '{"id": 8}')
    match = _logged("new", '{"id": 7}')
    replies.extend(
        [
            (200, "application/json", {"requests": [old]}),
            (200, "application/json", {"requests": [old, other, match]}),
            (200, "application/json", {"requests": [old, other, match]}),
            (200, "application/json", {}),
        ]
    )
    options = WebhookRegistryOptions(timeout=0, cleanup=CleanupStrategy.MATCHED_ONLY)
    with (
        api_request_context() as api,
        WebhookRegistry(WireMockWebhookProvider(api, base), options) as registry,
    ):
        template = (
            WebhookTemplate("wanted", Event)
            .match_field("id", 7)
            .match_predicate("matches 7", lambda event: event.id == 7)
        )
        received = registry.wait_for(template)
        assert received.id == "new" and received.body == Event(7)
        assert received.header("X-Test") == "one, two"
        filter = WebhookFilter(
            since=datetime.fromtimestamp(1, UTC), method="post", url_pattern="/webhooks$"
        )
        assert [item.id for item in registry.received(filter)] == ["other", "new"]
    assert calls[-1][:2] == ("DELETE", "/__admin/requests/new")


def test_webhook_timeout_names_matchers_and_received_without_headers(http_stub):
    base, _, replies = http_stub
    replies.extend(
        [
            (200, "application/json", {"requests": []}),
            (200, "application/json", {"requests": [_logged("unexpected", '{"id": 8}')]}),
            (200, "application/json", {}),
        ]
    )
    with (
        api_request_context() as api,
        WebhookRegistry(
            WireMockWebhookProvider(api, base), WebhookRegistryOptions(timeout=0)
        ) as registry,
    ):
        with pytest.raises(WebhookTimeoutError) as timeout:
            registry.wait_for(WebhookTemplate("wanted").match_field("id", 7))
    assert timeout.value.total_received == 1
    assert "field(id=7)" in str(timeout.value)
    assert '{"id": 8}' in str(timeout.value)
    assert "x-test" not in str(timeout.value)


def test_wiremock_malformed_admin_reply_fails(http_stub):
    base, _, replies = http_stub
    replies.append((200, "application/json", []))
    with api_request_context() as api:
        with pytest.raises(WebhookProviderError, match="invalid journal"):
            WireMockWebhookProvider(api, base).list()


@pytest.mark.parametrize(
    ("version", "provider_type", "expected_count"),
    [
        ("mockserver-5.15.0", MockServerWebhookProvider, 3),
        ("mockserver-9.4.1", MockServerWebhookProvider, 3),
        ("mockoon-9.5.0", MockoonWebhookProvider, 3),
        ("mockoon-9.12.0", MockoonWebhookProvider, 3),
    ],
)
def test_adapters_replay_versioned_journal_replies(
    http_stub, version, provider_type, expected_count
):
    base, calls, replies = http_stub
    raw = (Path(__file__).parent / "data" / "webhook" / f"{version}.json").read_bytes()
    replies.extend([(200, "application/json", raw), (200, "application/json", raw)])
    with api_request_context(base) as api:
        provider = provider_type(api)
        first = provider.list()
        repeated = provider.list()
    assert len(first) == expected_count, calls
    assert first == repeated
    assert len({item.id for item in first}) == len(first)
    assert [item.received_at for item in first] == sorted(item.received_at for item in first)
