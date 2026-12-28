"""Shared webhook journal types."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from types import MappingProxyType
from typing import Any, Generic, Protocol, TypeVar

T = TypeVar("T")


class WebhookProviderError(RuntimeError):
    """The mock server could not return a usable journal or perform an admin action."""


@dataclass(frozen=True)
class ReceivedWebhook(Generic[T]):
    id: str
    url: str
    method: str
    headers: Mapping[str, str] = field(repr=False)
    body: T = field(repr=False)
    raw_body: str = field(repr=False)
    json: bool
    received_at: datetime

    @classmethod
    def parse(
        cls,
        id: str,
        url: str,
        method: str,
        headers: Mapping[str, str],
        raw_body: str,
        received_at: datetime,
    ) -> ReceivedWebhook[Any]:
        try:
            value = json.loads(raw_body)
            is_json = True
        except ValueError:
            value = raw_body if raw_body else None
            is_json = False
        return cls(
            id,
            url,
            method.upper(),
            MappingProxyType({key.lower(): value for key, value in headers.items()}),
            value,
            raw_body,
            is_json,
            received_at,
        )

    def header(self, name: str) -> str | None:
        return self.headers.get(name.lower())


@dataclass(frozen=True)
class WebhookFilter:
    since: datetime | None = None
    method: str | None = None
    url_pattern: str | re.Pattern[str] | None = None

    def __post_init__(self) -> None:
        if self.since is not None and self.since.utcoffset() is None:
            raise ValueError("Webhook filter timestamps must include a timezone")
        if self.url_pattern is not None:
            object.__setattr__(self, "url_pattern", re.compile(self.url_pattern))

    def matches(self, webhook: ReceivedWebhook[Any]) -> bool:
        return (
            (self.since is None or webhook.received_at >= self.since)
            and (self.method is None or webhook.method == self.method.upper())
            and (self.url_pattern is None or re.search(self.url_pattern, webhook.url) is not None)
        )


ANY_WEBHOOK = WebhookFilter()


class WebhookProvider(Protocol):
    def list(self, filter: WebhookFilter = ANY_WEBHOOK) -> list[ReceivedWebhook[Any]]: ...
    def delete(self, id: str) -> None: ...
    def reset(self) -> None: ...


def _filtered(
    items: Iterable[ReceivedWebhook[Any]], filter: WebhookFilter
) -> list[ReceivedWebhook[Any]]:
    return [item for item in items if filter.matches(item)]
