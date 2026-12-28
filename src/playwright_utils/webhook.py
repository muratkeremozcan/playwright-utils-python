"""Wait for typed webhooks through a mock server's request journal."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass, field, replace
from enum import Enum
from functools import partial as bind
from typing import Any, Generic, Self, TypeVar, cast

from ._json import MISSING, decode_as, equal, normalize, partial
from ._webhook_providers import MockoonWebhookProvider as MockoonWebhookProvider
from ._webhook_providers import MockServerWebhookProvider as MockServerWebhookProvider
from ._webhook_providers import WireMockWebhookProvider as WireMockWebhookProvider
from ._webhook_types import ANY_WEBHOOK
from ._webhook_types import ReceivedWebhook as ReceivedWebhook
from ._webhook_types import WebhookFilter as WebhookFilter
from ._webhook_types import WebhookProvider as WebhookProvider
from ._webhook_types import WebhookProviderError as WebhookProviderError
from .log import log
from .recurse import RecurseOptions, RecurseTimeoutError, recurse

T = TypeVar("T")


class WebhookPayloadError(ValueError):
    """A matching request body could not be decoded into the requested type."""


class CleanupStrategy(Enum):
    FULL_RESET = "full_reset"
    MATCHED_ONLY = "matched_only"


@dataclass(frozen=True)
class WebhookRegistryOptions:
    timeout: float = 30
    interval: float = 1
    cleanup: CleanupStrategy = CleanupStrategy.FULL_RESET

    def __post_init__(self) -> None:
        RecurseOptions(timeout=self.timeout, interval=self.interval)


def _path_value(value: Any, path: str) -> Any:
    for part in path.split("."):
        if isinstance(value, dict):
            value = value.get(part, MISSING)
        elif isinstance(value, list) and part.isdecimal() and int(part) < len(value):
            value = value[int(part)]
        else:
            return MISSING
    return value


@dataclass(frozen=True)
class WebhookTemplate(Generic[T]):
    name: str
    body_type: type[T] | None = None
    timeout: float | None = None
    interval: float | None = None
    _matchers: tuple[tuple[str, Callable[[ReceivedWebhook[Any]], bool]], ...] = field(
        default=(), repr=False
    )

    def __post_init__(self) -> None:
        RecurseOptions(
            timeout=30 if self.timeout is None else self.timeout,
            interval=1 if self.interval is None else self.interval,
        )

    def match_field(self, path: str, value: object) -> Self:
        expected = normalize(value)
        return self._add(
            f"field({path}={expected!r})",
            lambda item: equal(_path_value(item.body, path), expected),
        )

    def match_partial(self, value: object) -> Self:
        expected = normalize(value)
        return self._add(f"partial({expected!r})", lambda item: partial(item.body, expected))

    def match_predicate(self, description: str, condition: Callable[[T], bool]) -> Self:
        def matches(item: ReceivedWebhook[Any]) -> bool:
            try:
                if item.body is None:
                    return False
                return condition(self._typed(item).body)
            except (WebhookPayloadError, AssertionError):
                return False

        return self._add(description, matches)

    def _add(self, description: str, check: Callable[[ReceivedWebhook[Any]], bool]) -> Self:
        return replace(self, _matchers=(*self._matchers, (description, check)))

    def _matches(self, item: ReceivedWebhook[Any]) -> bool:
        return all(check(item) for _, check in self._matchers)

    def _typed(self, item: ReceivedWebhook[Any]) -> ReceivedWebhook[T]:
        if self.body_type is None:
            return item
        try:
            if not item.json and self.body_type is not str:
                raise ValueError("body is not JSON")
            body = decode_as(item.raw_body.encode(), self.body_type) if item.json else item.body
        except (TypeError, ValueError) as error:
            raise WebhookPayloadError(
                f"Webhook {self.name!r} has an incompatible body ({type(error).__name__})"
            ) from None
        return replace(item, body=body)


class WebhookTimeoutError(TimeoutError):
    def __init__(
        self,
        template: WebhookTemplate[Any],
        timeout: float,
        count: int,
        received: list[ReceivedWebhook[Any]],
        matched: int,
    ) -> None:
        self.template_name = template.name
        self.timeout = timeout
        self.expected_count = count
        self.matched_count = matched
        self.received_webhooks = tuple(received[-10:])
        self.total_received = len(received)
        self.matcher_details = tuple(description for description, _ in template._matchers)
        lines = [
            f"Webhook {template.name!r} timed out after {timeout:g}s. "
            f"Expected {count}, matched {matched} of {self.total_received} received.",
            f"Matchers: {', '.join(self.matcher_details)}",
        ]
        for item in self.received_webhooks:
            lines.append(
                f"  {item.received_at.isoformat()} {item.method} {item.url} {item.raw_body[:1000]}"
            )
        super().__init__("\n".join(lines))


class WebhookRegistry(AbstractContextManager["WebhookRegistry"]):
    """Track requests that arrived after this registry took its journal snapshot."""

    def __init__(
        self, provider: WebhookProvider, options: WebhookRegistryOptions = WebhookRegistryOptions()
    ) -> None:
        self.provider = provider
        self.options = options
        self._baseline = {item.id for item in provider.list()}
        self._matched: set[str] = set()

    def received(self, filter: WebhookFilter = ANY_WEBHOOK) -> list[ReceivedWebhook[Any]]:
        return sorted(
            (item for item in self.provider.list(filter) if item.id not in self._baseline),
            key=lambda item: item.received_at,
        )

    def wait_for(self, template: WebhookTemplate[T]) -> ReceivedWebhook[T]:
        return self.wait_for_count(template, 1)[0]

    def wait_for_count(self, template: WebhookTemplate[T], count: int) -> list[ReceivedWebhook[T]]:
        if count < 1:
            raise ValueError("Expected webhook count must be positive")
        timeout = template.timeout if template.timeout is not None else self.options.timeout
        interval = template.interval if template.interval is not None else self.options.interval
        matched: list[ReceivedWebhook[Any]] = []

        def enough(items: list[ReceivedWebhook[Any]]) -> bool:
            matched[:] = [item for item in items if template._matches(item)]
            return len(matched) >= count

        try:
            recurse(self.received, enough, RecurseOptions(timeout=timeout, interval=interval))
        except RecurseTimeoutError as error:
            raise WebhookTimeoutError(
                template,
                timeout,
                count,
                cast(list[ReceivedWebhook[Any]], error.last_value),
                len(matched),
            ) from None
        selected = [template._typed(item) for item in matched[:count]]
        self._matched.update(item.id for item in selected)
        return selected

    def cleanup(self) -> None:
        """Reset the journal or remove returned webhooks according to the cleanup strategy."""
        if self.options.cleanup is CleanupStrategy.FULL_RESET:
            self._try_cleanup(self.provider.reset)
            self._matched.clear()
        else:
            completed = {
                id
                for id in sorted(self._matched)
                if self._try_cleanup(bind(self.provider.delete, id))
            }
            self._matched.difference_update(completed)

    @staticmethod
    def _try_cleanup(action: Callable[[], None]) -> bool:
        try:
            action()
        except Exception as error:
            log.warning(f"Webhook cleanup failed ({type(error).__name__})")
            return False
        return True

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc: Any) -> None:
        self.cleanup()
