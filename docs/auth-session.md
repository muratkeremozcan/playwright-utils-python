# Auth session

Provide the application's login, token extraction, and expiry rules. The
library reads and renews the storage state for each environment and user.

```python
from playwright_utils.auth import AuthOptions, AuthProvider, AuthSession, StorageState


class ServiceAuth(AuthProvider):
    def login(self, context):
        response = context.request.post("/login", data={"user": context.user})
        assert response.ok
        return StorageState(context.request.storage_state())

    def extract_token(self, state):
        return state.cookie("app-jwt")

    def is_expired(self, token):
        return token_has_expired(token)


session = AuthSession(ServiceAuth(), base_url="https://api.example.com")
admin = session.token(AuthOptions(user="admin"))
```

The provider can use any login mechanism. Accessing `context.request` opens
an isolated Playwright context only when needed. A plain caller can supply a
context via `request=`. A provider receiving a token in a response can use
`StorageState.of_cookie`. Use `storage_state(...).as_playwright()` to load a
cached state into another Playwright API context.

User and environment default to `default` and `local`. `TEST_ENV` supplies
the environment when the caller leaves it unspecified. Override
`AuthProvider.user` or `environment` for application-specific names.

## Pytest

```python
import pytest

from playwright_utils.auth import AuthSession


@pytest.fixture(scope="session")
def auth_session():
    return AuthSession(ServiceAuth())


@pytest.mark.auth_user("reader")
def test_tokens(auth_token, auth_token_for):
    assert auth_token
    assert auth_token_for("admin")
```

The closest marker picks the default user. An explicit user passed to
`auth_token_for` or supplied via indirect `auth_token` parametrization takes
precedence. `@pytest.mark.auth_session_enabled(False)` supplies an empty token
without resolving the auth provider fixture.

## Cache

Storage defaults to `.auth/<environment>/<user>/storage-state.json`. Components
with path separators are encoded, and POSIX state files are owner-only. The
state contains credentials. Keep `.auth/` ignored by Git. State writes are
atomic. A process lock prevents duplicate login for the same user and
environment. Each call rereads storage, and `clear_token` removes the state
under the same lock. A failed login or token extraction raises
`AuthSessionError`. A corrupt or expired cached state triggers a fresh login.
