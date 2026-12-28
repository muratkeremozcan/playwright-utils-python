"""Typed synchronous HTTP requests over Playwright's API request context."""

from __future__ import annotations

import json
import math
import os
import random
import threading
import time
from collections.abc import Iterator, Mapping
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Generic, Self, TypeVar, overload
from urllib.parse import urlencode, urlsplit

from playwright.sync_api import APIRequestContext, Error, Playwright, StorageState, sync_playwright
from pydantic import TypeAdapter

from ._json import MISSING, decode_as, normalize
from .log import log

if TYPE_CHECKING:
    from .schema import SchemaSource, ValidateSchemaOptions, ValidationResult

ResponseT = TypeVar("ResponseT")
BodyT = TypeVar("BodyT")
QueryT = TypeVar("QueryT")
T = TypeVar("T")
_METHODS = frozenset({"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"})
_UNSET = object()


@dataclass(frozen=True)
class ApiRetryConfig:
    """Retry budget and exponential backoff in seconds."""

    max_retries: int = 3
    initial_delay: float = 0.1
    backoff_multiplier: float = 2
    max_delay: float = 5
    jitter: bool = True
    retry_status_codes: frozenset[int] = frozenset({500, 502, 503, 504})

    def __post_init__(self) -> None:
        if not isinstance(self.max_retries, int) or self.max_retries < 0:
            raise ValueError("max_retries must be a nonnegative integer")
        for delay in (self.initial_delay, self.max_delay):
            if not math.isfinite(delay) or delay < 0:
                raise ValueError("retry delays must be finite and nonnegative")
        if not math.isfinite(self.backoff_multiplier) or self.backoff_multiplier < 1:
            raise ValueError("backoff_multiplier must be finite and at least 1")
        object.__setattr__(self, "retry_status_codes", frozenset(self.retry_status_codes))

    @classmethod
    def none(cls) -> Self:
        return cls(max_retries=0)


@dataclass(frozen=True)
class ApiOperation(Generic[ResponseT, BodyT, QueryT]):
    """Endpoint descriptor suitable for emission by an OpenAPI generator."""

    method: str
    path: str
    response_type: type[ResponseT]

    def __post_init__(self) -> None:
        if self.method not in _METHODS:
            raise ValueError(f"Unsupported operation method: {self.method}")


@dataclass(frozen=True)
class ApiResponse(Generic[ResponseT]):
    """A detached response. Raw bytes remain available after context disposal."""

    status: int
    body: ResponseT | None = field(repr=False)
    headers: Mapping[str, str] = field(repr=False)
    raw_body: bytes = field(repr=False)
    _validation_result: ValidationResult | None = field(
        default=None, init=False, repr=False, compare=False
    )

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300

    def validate_schema(
        self, schema: SchemaSource, options: ValidateSchemaOptions | None = None
    ) -> Self:
        """Validate the wire payload and attach the result for chained assertions."""
        from .schema import SchemaValidator

        try:
            value = _wire_value(self.raw_body, _media_type(self.headers))
        except ValueError:
            value = MISSING
        result = SchemaValidator().validate_schema(schema, value, options)
        object.__setattr__(self, "_validation_result", result)
        return self

    @property
    def validation_result(self) -> ValidationResult:
        if self._validation_result is None:
            raise RuntimeError("Call validate_schema first")
        return self._validation_result


class ApiNetworkError(RuntimeError):
    def __init__(self, method: str, attempts: int, reason: str) -> None:
        self.attempts = attempts
        super().__init__(f"{method} request failed after {attempts} attempt(s): {reason}")


def _safe_target(url: str) -> str:
    # Query, fragment and embedded user information can contain credentials.
    parts = urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc.rsplit('@', 1)[-1]}" if parts.netloc else ""
    return origin + parts.path


def _query_object(value: object) -> dict[str, str]:
    data = normalize(value)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError("Operation query must have named fields")
    result: dict[str, str] = {}

    def visit(name: str, item: Any) -> None:
        if isinstance(item, dict):
            for key, child in item.items():
                visit(f"{name}[{key}]", child)
        elif isinstance(item, list):
            for index, child in enumerate(item):
                visit(f"{name}[{index}]", child)
        elif item is not None:
            result[name] = _query_value(item)

    for name, item in data.items():
        visit(name, item)
    return result


def _query_value(value: object) -> str:
    return str(value).lower() if isinstance(value, bool) else str(value)


class OperationRequest(Generic[ResponseT, BodyT, QueryT]):
    """Fluent request builder with independent response, body and query types."""

    def __init__(
        self, client: ApiRequest, method: str, path: str, response_type: type[ResponseT] | None
    ) -> None:
        self._client = client
        self._method = method
        self._path = path
        self._response_type = response_type
        self._base_url: str | None = None
        self._headers: dict[str, str] = {}
        self._query: dict[str, str] = {}
        self._raw_params: dict[str, str] = {}
        self._body: object = _UNSET
        self._timeout: float | None = None
        self._retry = ApiRetryConfig()
        self._log_step = True

    def base_url(self, url: str) -> Self:
        self._base_url = url
        return self

    def header(self, name: str, value: str) -> Self:
        self._headers[name.lower()] = value
        return self

    def headers(self, values: Mapping[str, str]) -> Self:
        for name, value in values.items():
            self.header(name, value)
        return self

    def query(self, value: QueryT) -> Self:
        self._query = _query_object(value)
        return self

    def param(self, name: str, value: object) -> Self:
        if value is not None:
            self._raw_params[name] = _query_value(value)
        return self

    def params(self, values: Mapping[str, object]) -> Self:
        for name, value in values.items():
            self.param(name, value)
        return self

    def body(self, value: BodyT) -> Self:
        self._body = value
        return self

    def timeout(self, seconds: float) -> Self:
        if not math.isfinite(seconds):
            raise ValueError("request timeout must be finite")
        self._timeout = seconds * 1000 if seconds >= 0 else None
        return self

    def retry(self, config: ApiRetryConfig) -> Self:
        self._retry = config
        return self

    def log_step(self, enabled: bool) -> Self:
        self._log_step = enabled
        return self

    @overload
    def send(self) -> ApiResponse[ResponseT]: ...
    @overload
    def send(self, response_type: type[T]) -> ApiResponse[T]: ...

    def send(self, response_type: type[Any] | None = None) -> ApiResponse[Any]:
        """Send the configured request and decode the final response."""
        base = self._base_url if self._base_url is not None else self._client.base_url
        url = f"{base.rstrip('/')}/{self._path.lstrip('/')}" if base else self._path
        target = f"{self._method} {_safe_target(url)}"
        body = self._body
        headers = dict(self._headers)
        if body is not _UNSET and not isinstance(body, (str, bytes)):
            body = json.dumps(normalize(body), allow_nan=False).encode()
            headers.setdefault("content-type", "application/json")
        options: dict[str, Any] = {
            "method": self._method,
            "headers": headers,
            "params": urlencode(self._query | self._raw_params) or None,
            "timeout": self._timeout,
            "fail_on_status_code": False,
            "max_retries": 0,
        }
        if body is not _UNSET:
            options["data"] = body

        def action() -> ApiResponse[Any]:
            return self._send(url, options, response_type or self._response_type)

        return log.step(target, action) if self._log_step else action()

    def _send(
        self, url: str, options: dict[str, Any], response_type: type[Any] | None
    ) -> ApiResponse[Any]:
        retry = self._retry
        delay = min(retry.initial_delay, retry.max_delay)
        for attempt in range(1, retry.max_retries + 2):
            last_attempt = attempt > retry.max_retries
            try:
                response = self._client.context.fetch(url, **options)
            except Error as error:
                if last_attempt:
                    raise ApiNetworkError(self._method, attempt, type(error).__name__) from error
                reason = type(error).__name__
            else:
                try:
                    status = response.status
                    if last_attempt or status not in retry.retry_status_codes:
                        headers = response.headers
                        raw = response.body()
                        return ApiResponse(
                            status, _decode(raw, headers, response_type, status), headers, raw
                        )
                    reason = f"HTTP {status}"
                finally:
                    response.dispose()
            log.warning(f"{self._method} attempt {attempt} failed ({reason}); retrying")
            time.sleep(delay * (random.uniform(0.75, 1.25) if retry.jitter else 1))
            delay = min(delay * retry.backoff_multiplier, retry.max_delay)
        raise AssertionError("retry loop exhausted without a response or exception")


def _media_type(headers: Mapping[str, str]) -> str:
    return headers.get("content-type", "").partition(";")[0].strip().lower()


def _json_media(media: str) -> bool:
    return media == "application/json" or media.endswith("+json")


def _wire_value(raw: bytes, media: str) -> Any:
    if not raw:
        return MISSING
    if _json_media(media):
        return json.loads(raw)
    if media.startswith("text/"):
        return raw.decode("utf-8-sig")
    return MISSING


def _decode(
    raw: bytes, headers: Mapping[str, str], body_type: type[Any] | None, status: int
) -> Any:
    media = _media_type(headers)
    try:
        if raw and body_type is not None and _json_media(media):
            return decode_as(raw, body_type)
        value = _wire_value(raw, media)
        if value is MISSING:
            return None
        return (
            value
            if body_type is None
            else TypeAdapter(body_type).validate_python(value, strict=True)
        )
    except (ValueError, TypeError) as error:
        log.warning(f"HTTP {status} body could not be decoded ({type(error).__name__})")
        return None


class ApiRequest:
    """Create request builders over a caller-owned Playwright context."""

    def __init__(self, context: APIRequestContext, base_url: str | None = None) -> None:
        self.context = context
        self.base_url = base_url

    def operation(
        self, operation: ApiOperation[ResponseT, BodyT, QueryT]
    ) -> OperationRequest[ResponseT, BodyT, QueryT]:
        return OperationRequest(self, operation.method, operation.path, operation.response_type)

    def request(self, method: str, path: str) -> OperationRequest[Any, Any, Any]:
        if method not in _METHODS:
            raise ValueError(f"Unsupported request method: {method}")
        return OperationRequest(self, method, path, None)

    def get(self, path: str) -> OperationRequest[Any, Any, Any]:
        return self.request("GET", path)

    def post(self, path: str) -> OperationRequest[Any, Any, Any]:
        return self.request("POST", path)

    def put(self, path: str) -> OperationRequest[Any, Any, Any]:
        return self.request("PUT", path)

    def patch(self, path: str) -> OperationRequest[Any, Any, Any]:
        return self.request("PATCH", path)

    def delete(self, path: str) -> OperationRequest[Any, Any, Any]:
        return self.request("DELETE", path)

    def head(self, path: str) -> OperationRequest[Any, Any, Any]:
        return self.request("HEAD", path)


@dataclass
class _Runtime:
    playwright: Playwright
    stack: ExitStack
    contexts: int = 0


_RUNTIME = threading.local()


@contextmanager
def _playwright_runtime() -> Iterator[Playwright]:
    runtime: _Runtime | None = getattr(_RUNTIME, "runtime", None)
    if runtime is None:
        stack = ExitStack()
        runtime = _Runtime(stack.enter_context(sync_playwright()), stack)
        _RUNTIME.runtime = runtime
    runtime.contexts += 1
    try:
        yield runtime.playwright
    finally:
        runtime.contexts -= 1
        if not runtime.contexts:
            del _RUNTIME.runtime
            runtime.stack.close()


@contextmanager
def api_request_context(
    base_url: str | None = None,
    *,
    storage_state: StorageState | None = None,
) -> Iterator[ApiRequest]:
    """Open and dispose a browserless request context on the current thread."""
    base_url = base_url if base_url is not None else os.getenv("BASE_URL") or None
    with _playwright_runtime() as playwright:
        context = playwright.request.new_context(base_url=base_url, storage_state=storage_state)
        try:
            yield ApiRequest(context, base_url)
        finally:
            context.dispose()
