"""HTTP journal adapters for WireMock, MockServer and Mockoon."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any, TypeVar
from urllib.parse import quote, urlencode

from ._webhook_types import (
    ANY_WEBHOOK,
    ReceivedWebhook,
    WebhookFilter,
    WebhookProviderError,
    _filtered,
)
from .api import ApiRequest, ApiResponse

T = TypeVar("T")


class _Admin:
    def __init__(
        self, api_request: ApiRequest, base_url: str | None, token: str | None = None
    ) -> None:
        self.api_request = api_request
        self.base_url = base_url
        self.token = token

    def send(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, object] | None = None,
        body: object = None,
        missing_ok: bool = False,
    ) -> ApiResponse[Any]:
        request = self.api_request.request(method, path).log_step(False)
        if self.base_url is not None:
            request.base_url(self.base_url)
        if self.token is not None:
            request.header("Authorization", f"Bearer {self.token}")
        if params:
            request.params(params)
        if body is not None:
            request.body(body)
        response = request.send()
        if response.status == 401 and path.startswith("/mockoon-admin/"):
            raise WebhookProviderError("Mockoon rejected the admin token")
        if not response.ok and not (response.status == 404 and missing_ok):
            raise WebhookProviderError(
                f"Journal {method} {path} failed with HTTP {response.status}"
            )
        return response


def _decode(server: str, parse: Callable[[], T]) -> T:
    try:
        return parse()
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError, OSError) as error:
        raise WebhookProviderError(
            f"{server} returned an invalid journal reply ({type(error).__name__})"
        ) from None


def _entries(data: Any) -> list[dict[str, Any]]:
    if not isinstance(data, list) or any(not isinstance(entry, dict) for entry in data):
        raise ValueError("journal must be an array of objects")
    return data


def _headers(raw: Any) -> dict[str, str]:
    return {
        key: ", ".join(map(str, values)) if isinstance(values, list) else str(values)
        for key, values in (raw or {}).items()
    }


def _epoch(value: Any) -> datetime:
    return datetime.fromtimestamp(float(value) / 1000, UTC)


def _body(value: Any) -> str:
    if isinstance(value, str):
        return value
    return "" if value is None else json.dumps(value, separators=(",", ":"), ensure_ascii=False)


class WireMockWebhookProvider:
    """Read and clean a WireMock-compatible request journal."""

    _path = "/__admin/requests"

    def __init__(self, api_request: ApiRequest, base_url: str | None = None) -> None:
        self._admin = _Admin(api_request, base_url)

    def list(self, filter: WebhookFilter = ANY_WEBHOOK) -> list[ReceivedWebhook[Any]]:
        body = self._admin.send("GET", self._path).body

        def parse() -> list[ReceivedWebhook[Any]]:
            if not isinstance(body, dict):
                raise ValueError("WireMock journal must be an object")
            if body.get("requestJournalDisabled"):
                raise WebhookProviderError("WireMock request journal is disabled")
            return _filtered((self._entry(item) for item in _entries(body["requests"])), filter)

        return _decode("WireMock", parse)

    @staticmethod
    def _entry(item: dict[str, Any]) -> ReceivedWebhook[Any]:
        request = item["request"]
        return ReceivedWebhook.parse(
            str(item["id"]),
            request.get("absoluteUrl") or request.get("url", ""),
            request.get("method", ""),
            _headers(request.get("headers")),
            _body(request.get("body")),
            _epoch(request.get("loggedDate", item.get("loggedDate"))),
        )

    def count(self, filter: WebhookFilter = ANY_WEBHOOK) -> int:
        return len(self.list(filter))

    def delete(self, id: str) -> None:
        self._admin.send("DELETE", f"{self._path}/{quote(id, safe='')}", missing_ok=True)

    def reset(self) -> None:
        self._admin.send("DELETE", self._path)

    def count_by_criteria(self, criteria: Mapping[str, Any]) -> int:
        response = self._admin.send("POST", self._path + "/count", body=dict(criteria))

        def parse() -> int:
            if not isinstance(response.body, dict):
                raise ValueError("WireMock count reply must be an object")
            return int(response.body["count"])

        return _decode("WireMock", parse)

    def remove_by_criteria(self, criteria: Mapping[str, Any]) -> None:
        self._admin.send("POST", self._path + "/remove", body=dict(criteria))


class _Ids:
    def __init__(self) -> None:
        self._windows: dict[str, tuple[int, int]] = {}

    def assign(self, items: list[ReceivedWebhook[Any]]) -> list[ReceivedWebhook[Any]]:
        items.sort(key=lambda item: item.received_at)
        keys = [self._key(item) if not item.id else "" for item in items]
        counts = Counter(key for key in keys if key)
        offsets = {}
        for key, count in counts.items():
            first, previous = self._windows.get(key, (0, 0))
            offsets[key] = first + max(0, previous - count)
        self._windows = {key: (offsets[key], count) for key, count in counts.items()}
        result = []
        for key, item in zip(keys, items, strict=True):
            if key:
                item = replace(item, id=f"{key}-{offsets[key]}")
                offsets[key] += 1
            result.append(item)
        return result

    @staticmethod
    def _key(item: ReceivedWebhook[Any]) -> str:
        content = json.dumps(
            [
                item.received_at.isoformat(),
                item.method,
                item.url,
                dict(item.headers),
                item.raw_body,
            ],
            sort_keys=True,
        )
        return hashlib.sha256(content.encode()).hexdigest()


class MockServerWebhookProvider:
    """Read MockServer log entries, including legacy log formats."""

    def __init__(self, api_request: ApiRequest, base_url: str | None = None) -> None:
        self._admin = _Admin(api_request, base_url)
        self._ids = _Ids()

    def list(self, filter: WebhookFilter = ANY_WEBHOOK) -> list[ReceivedWebhook[Any]]:
        response = self._admin.send(
            "PUT", "/mockserver/retrieve", params={"type": "REQUESTS", "format": "LOG_ENTRIES"}
        )
        items = _decode(
            "MockServer", lambda: [self._entry(item) for item in _entries(response.body)]
        )
        return _filtered(self._ids.assign(items), filter)

    @staticmethod
    def _entry(item: dict[str, Any]) -> ReceivedWebhook[Any]:
        request = item["httpRequest"]
        params = request.get("queryStringParameters") or {}
        query = urlencode(params, doseq=True, safe=":/,@", quote_via=quote)
        target = request.get("path") or ""
        instant = (
            _epoch(item["epochTime"])
            if item.get("epochTime") is not None
            else datetime.strptime(item["timestamp"], "%Y-%m-%d %H:%M:%S.%f").replace(tzinfo=UTC)
        )
        return ReceivedWebhook.parse(
            str(item.get("correlationId") or ""),
            target + ("?" + query if query else ""),
            request.get("method") or "",
            _headers(request.get("headers")),
            _body(request.get("body")),
            instant,
        )

    def delete(self, id: str) -> None:
        """Single-entry deletion is unavailable on MockServer."""

    def reset(self) -> None:
        self._admin.send("PUT", "/mockserver/clear", params={"type": "log"})
        self._ids = _Ids()


class MockoonWebhookProvider:
    """Read inbound Mockoon log entries with optional admin authentication."""

    _path = "/mockoon-admin/logs"

    def __init__(
        self, api_request: ApiRequest, base_url: str | None = None, admin_token: str | None = None
    ) -> None:
        self._admin = _Admin(api_request, base_url, admin_token)
        self._ids = _Ids()

    def list(self, filter: WebhookFilter = ANY_WEBHOOK) -> list[ReceivedWebhook[Any]]:
        response = self._admin.send("GET", self._path, params={"limit": 2**31 - 1})

        def parse() -> list[ReceivedWebhook[Any]]:
            items = []
            for item in _entries(response.body):
                if item.get("type") == "callback":
                    continue
                request = item["request"]
                target = request.get("urlPath") or ""
                if target.startswith("/mockoon-admin"):
                    continue
                query = request.get("query")
                headers: dict[str, list[str]] = {}
                for header in request.get("headers") or []:
                    headers.setdefault(header["key"].lower(), []).append(header["value"])
                items.append(
                    ReceivedWebhook.parse(
                        str(item.get("uuid") or ""),
                        target + ("?" + query if query else ""),
                        request.get("method") or "",
                        _headers(headers),
                        _body(request.get("body")),
                        _epoch(item["timestampMs"]),
                    )
                )
            return items

        return _filtered(self._ids.assign(_decode("Mockoon", parse)), filter)

    def delete(self, id: str) -> None:
        """Single-entry deletion is unavailable on Mockoon."""

    def reset(self) -> None:
        self._admin.send("POST", self._path + "/purge")
        self._ids = _Ids()
