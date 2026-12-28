"""Provider-driven Playwright storage state with an atomic, locked disk cache."""

from __future__ import annotations

import json
import os
import string
import tempfile
from collections.abc import Iterator, Mapping
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from filelock import FileLock
from playwright.sync_api import APIRequestContext
from playwright.sync_api import StorageState as PlaywrightStorageState

from .api import api_request_context
from .log import log


class AuthSessionError(RuntimeError):
    """An auth session could not be loaded, renewed or saved."""


class StorageState:
    """A serialized Playwright storage state. Its representation hides credentials."""

    def __init__(self, state: Mapping[str, Any]) -> None:
        self._json = json.dumps(dict(state), allow_nan=False)

    @classmethod
    def parse(cls, text: str) -> StorageState:
        try:
            state = json.loads(text)
            if isinstance(state, dict):
                return cls(state)
        except (ValueError, TypeError):
            pass
        raise AuthSessionError("The storage state must be a valid JSON object")

    @classmethod
    def of_cookie(cls, name: str, value: str, domain: str, *, secure: bool = True) -> StorageState:
        return cls(
            {
                "cookies": [
                    {
                        "name": name,
                        "value": value,
                        "domain": domain,
                        "path": "/",
                        "expires": -1,
                        "httpOnly": True,
                        "secure": secure,
                        "sameSite": "Lax",
                    }
                ],
                "origins": [],
            }
        )

    def json(self) -> str:
        return self._json

    def as_playwright(self) -> PlaywrightStorageState:
        return cast(PlaywrightStorageState, json.loads(self._json))

    def cookie(self, name: str) -> str | None:
        state = self.as_playwright()
        return next(
            (entry["value"] for entry in state.get("cookies", []) if entry["name"] == name), None
        )

    def local_storage(self, name: str) -> str | None:
        state = self.as_playwright()
        return next(
            (
                entry["value"]
                for origin in state.get("origins", [])
                for entry in origin["localStorage"]
                if entry["name"] == name
            ),
            None,
        )

    def __repr__(self) -> str:
        return "StorageState(content hidden)"


@dataclass(frozen=True)
class AuthOptions:
    user: str | None = None
    environment: str | None = None


class LoginContext:
    """Login identity and a lazily opened, isolated request context."""

    def __init__(
        self,
        user: str,
        environment: str,
        stack: ExitStack,
        base_url: str | None,
        request: APIRequestContext | None,
    ) -> None:
        self.user = user
        self.environment = environment
        self._stack = stack
        self._base_url = base_url
        self._request = request

    @property
    def request(self) -> APIRequestContext:
        if self._request is None:
            self._request = self._stack.enter_context(api_request_context(self._base_url)).context
        return self._request


class AuthProvider:
    """Application-specific login and token expiry hooks."""

    def environment(self, requested: AuthOptions) -> str:
        return requested.environment if requested.environment is not None else "local"

    def user(self, requested: AuthOptions) -> str:
        return requested.user if requested.user is not None else "default"

    def extract_token(self, state: StorageState) -> str | None:
        raise NotImplementedError

    def is_expired(self, token: str) -> bool:
        raise NotImplementedError

    def login(self, context: LoginContext) -> StorageState:
        raise NotImplementedError


_ACTIVE: ContextVar[frozenset[Path]] = ContextVar("playwright_utils_auth", default=frozenset())
_SAFE = frozenset(string.ascii_letters + string.digits + "._@+-")
_RESERVED = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"{prefix}{i}" for prefix in ("COM", "LPT") for i in range(1, 10)}
)


def _component(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AuthSessionError("Auth environment and user must have nonblank names")
    encoded = "".join(
        chr(byte) if chr(byte) in _SAFE else f"%{byte:02X}" for byte in value.encode("utf-8")
    )
    if encoded.endswith("."):
        encoded = encoded[:-1] + "%2E"
    if encoded.split(".", 1)[0].upper() in _RESERVED:
        encoded = f"%{ord(encoded[0]):02X}" + encoded[1:]
    return encoded


def _private_directory(parent: Path, name: str) -> Path:
    path = parent / name
    path.mkdir(mode=0o700, exist_ok=True)
    if path.is_symlink() or (name not in {item.name for item in parent.iterdir()}):
        raise AuthSessionError(f"Auth storage name has an alias or symlink: {name!r}")
    return path


def _atomic_save(path: Path, state: StorageState) -> None:
    with tempfile.NamedTemporaryFile(
        dir=path.parent, prefix=".storage-", delete=False, mode="w", encoding="utf-8"
    ) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(state.json())
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


class AuthSession:
    """Cache one storage state per environment and user across threads and processes."""

    def __init__(
        self,
        provider: AuthProvider,
        *,
        storage_dir: str | Path = ".auth",
        base_url: str | None = None,
    ) -> None:
        self.provider = provider
        self.storage_dir = Path(storage_dir).absolute()
        self.base_url = base_url

    def token(
        self,
        options: AuthOptions = AuthOptions(),
        *,
        request: APIRequestContext | None = None,
        base_url: str | None = None,
    ) -> str:
        return self._load(options, request, base_url)[0]

    def storage_state(
        self,
        options: AuthOptions = AuthOptions(),
        *,
        request: APIRequestContext | None = None,
        base_url: str | None = None,
    ) -> StorageState:
        return self._load(options, request, base_url)[1]

    def clear_token(self, options: AuthOptions = AuthOptions()) -> None:
        with self._locked(options) as (path, _, _):
            path.unlink(missing_ok=True)

    @contextmanager
    def _locked(self, options: AuthOptions) -> Iterator[tuple[Path, str, str]]:
        environment_override = os.getenv("TEST_ENV", "").strip() or None
        requested = AuthOptions(
            options.user,
            options.environment if options.environment is not None else environment_override,
        )
        user = self.provider.user(requested)
        environment = self.provider.environment(requested)
        try:
            self.storage_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
            folder = _private_directory(
                _private_directory(self.storage_dir, _component(environment)), _component(user)
            )
            path = folder.resolve() / "storage-state.json"
            if path in _ACTIVE.get():
                raise AuthSessionError("A login requested the session it is already creating")
            active = _ACTIVE.set(_ACTIVE.get() | {path})
            try:
                with FileLock(path.with_name("session.lock"), mode=0o600):
                    if path.is_symlink():
                        raise AuthSessionError("Auth storage state is a symlink")
                    yield path, user, environment
            finally:
                _ACTIVE.reset(active)
        except OSError as error:
            raise AuthSessionError(
                f"Cannot access auth storage for {user!r} in {environment!r}"
            ) from error

    def _load(
        self, options: AuthOptions, request: APIRequestContext | None, base_url: str | None
    ) -> tuple[str, StorageState]:
        with self._locked(options) as (path, user, environment):
            try:
                state = StorageState.parse(path.read_text(encoding="utf-8"))
                token = self.provider.extract_token(state)
                if token and not self.provider.is_expired(token):
                    return token, state
            except FileNotFoundError:
                pass
            except Exception as error:
                log.warning(f"Refreshing unreadable auth state ({type(error).__name__})")
            try:
                with ExitStack() as stack:
                    state = self.provider.login(
                        LoginContext(user, environment, stack, self.base_url or base_url, request)
                    )
            except Exception as error:
                raise AuthSessionError(f"Login failed for {user!r} in {environment!r}") from error
            try:
                token = self.provider.extract_token(state)
            except Exception as error:
                raise AuthSessionError(
                    f"Could not extract token for {user!r} in {environment!r} ({type(error).__name__})"
                ) from None
            if not isinstance(token, str) or not token.strip():
                raise AuthSessionError(f"Login supplied no token for {user!r} in {environment!r}")
            _atomic_save(path, state)
            return token, state
