"""Pytest fixtures and test-specific logging for Playwright Utils."""

from __future__ import annotations

from collections.abc import Callable, Iterator

import pytest

from .api import ApiRequest, api_request_context
from .auth import AuthOptions, AuthSession, AuthSessionError
from .log import Logger, _test_context, log
from .schema import SchemaValidator
from .webhook import WebhookProvider, WebhookRegistry, WebhookRegistryOptions


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addini("playwright_utils_base_url", "Base URL for API request and login contexts")


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "auth_user(name): choose the default login for this test")
    config.addinivalue_line(
        "markers", "auth_session_enabled(enabled): enable or disable auth for this test"
    )


@pytest.hookimpl(wrapper=True)
def pytest_runtest_protocol(item: pytest.Item) -> Iterator[None]:
    with _test_context(item.nodeid):
        yield


@pytest.fixture
def playwright_utils_base_url(pytestconfig: pytest.Config) -> str | None:
    return pytestconfig.getini("playwright_utils_base_url") or None


@pytest.fixture
def api_request(playwright_utils_base_url: str | None) -> Iterator[ApiRequest]:
    with api_request_context(playwright_utils_base_url) as request:
        yield request


@pytest.fixture
def schema_validator() -> SchemaValidator:
    return SchemaValidator()


@pytest.fixture
def test_log() -> Logger:
    return log


@pytest.fixture
def auth_session() -> AuthSession:
    """Override in conftest.py with an application-specific AuthSession."""
    raise AuthSessionError("Define an auth_session fixture that returns AuthSession(provider)")


@pytest.fixture
def auth_token_for(
    request: pytest.FixtureRequest, playwright_utils_base_url: str | None
) -> Callable[[str | None], str]:
    """Resolve a named user, a test's marked user, or the provider's default."""
    user_marker = request.node.get_closest_marker("auth_user")
    enabled_marker = request.node.get_closest_marker("auth_session_enabled")

    def token(user: str | None = None) -> str:
        if enabled_marker is not None and not enabled_marker.args[0]:
            return ""
        if user is None and user_marker is not None:
            user = user_marker.args[0]
        session: AuthSession = request.getfixturevalue("auth_session")
        return session.token(AuthOptions(user=user), base_url=playwright_utils_base_url)

    return token


@pytest.fixture
def auth_token(request: pytest.FixtureRequest, auth_token_for: Callable[[str | None], str]) -> str:
    """Inject a token, optionally selecting a user with indirect parametrization."""
    return auth_token_for(getattr(request, "param", None))


@pytest.fixture
def webhook_provider() -> Callable[[ApiRequest], WebhookProvider]:
    """Override in conftest.py with a function that builds a webhook provider."""
    raise pytest.UsageError("Define a webhook_provider fixture that returns a provider factory")


@pytest.fixture
def webhook_options() -> WebhookRegistryOptions:
    return WebhookRegistryOptions()


@pytest.fixture
def webhooks(
    webhook_provider: Callable[[ApiRequest], WebhookProvider],
    webhook_options: WebhookRegistryOptions,
    playwright_utils_base_url: str | None,
) -> Iterator[WebhookRegistry]:
    with api_request_context(playwright_utils_base_url) as request:
        with WebhookRegistry(webhook_provider(request), webhook_options) as registry:
            yield registry
