import os
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest

from playwright_utils.auth import (
    AuthOptions,
    AuthProvider,
    AuthSession,
    AuthSessionError,
    StorageState,
)


class Provider(AuthProvider):
    def __init__(self):
        self.logins = 0
        self.expired = set()

    def login(self, context):
        self.logins += 1
        return StorageState.of_cookie("token", f"{context.user}:{self.logins}", "example.test")

    def extract_token(self, state):
        return state.cookie("token")

    def is_expired(self, token):
        return token in self.expired


def test_parallel_token_reuse_with_cache_refresh(tmp_path, monkeypatch):
    monkeypatch.setenv("TEST_ENV", "staging")
    provider = Provider()
    session = AuthSession(provider, storage_dir=tmp_path)
    options = AuthOptions("team/admin")
    with ThreadPoolExecutor(10) as pool:
        tokens = list(pool.map(lambda _: session.token(options), range(20)))
    assert tokens == ["team/admin:1"] * 20
    cached = tmp_path / "staging" / "team%2Fadmin" / "storage-state.json"
    assert cached.is_file()
    if os.name == "posix":
        assert cached.stat().st_mode & 0o077 == 0
        assert cached.parent.stat().st_mode & 0o077 == 0
    provider.expired.add(tokens[0])
    assert session.token(options) == "team/admin:2"
    cached.write_text("corrupt", encoding="utf-8")
    assert session.token(options) == "team/admin:3"
    session.clear_token(options)
    assert not cached.exists()
    assert session.token(AuthOptions("reader")) == "reader:4"


def test_cross_process_auth_serializes_login(tmp_path):
    import subprocess

    script = """
import sys
from pathlib import Path
from playwright_utils.auth import AuthProvider, AuthSession, StorageState

class Provider(AuthProvider):
    def login(self, context):
        with (Path(sys.argv[1]) / "logins").open("a") as stream:
            stream.write("login\\n")
        return StorageState.of_cookie("token", "shared", "example.test")

    def extract_token(self, state):
        return state.cookie("token")

    def is_expired(self, token):
        return False

assert AuthSession(Provider(), storage_dir=Path(sys.argv[1]) / "auth").token() == "shared"
"""

    def run(_: int) -> None:
        subprocess.run([sys.executable, "-c", script, str(tmp_path)], check=True, timeout=20)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(run, range(4)))
    assert (tmp_path / "logins").read_text().splitlines() == ["login"]


def test_auth_recursive_login_raises(tmp_path):
    class RecursiveProvider(Provider):
        def login(self, context):
            session.token()
            raise AssertionError

    session = AuthSession(RecursiveProvider(), storage_dir=tmp_path)
    with pytest.raises(AuthSessionError) as failure:
        session.token()
    assert "already creating" in str(failure.value.__cause__)


def test_pytest_injects_chosen_and_disabled_credentials(pytester):
    pytester.makeconftest("""
import pytest
from playwright_utils.auth import AuthProvider, AuthSession, StorageState

class Provider(AuthProvider):
    def login(self, context):
        return StorageState.of_cookie("token", context.user, "example.test")

    def extract_token(self, state):
        return state.cookie("token")

    def is_expired(self, token):
        return False

@pytest.fixture
def auth_session(tmp_path):
    return AuthSession(Provider(), storage_dir=tmp_path)
""")
    pytester.makepyfile("""
import pytest

def test_default(auth_token):
    assert auth_token == "default"

@pytest.mark.auth_user("reader")
class TestRole:
    def test_marked(self, auth_token, auth_token_for):
        assert auth_token == "reader"
        assert auth_token_for("admin") == "admin"

    @pytest.mark.parametrize("auth_token", ["override"], indirect=True)
    def test_override(self, auth_token):
        assert auth_token == "override"

    @pytest.mark.auth_session_enabled(False)
    def test_disabled(self, auth_token, auth_token_for, request):
        assert auth_token == auth_token_for("admin") == ""
        assert "auth_session" not in request.fixturenames
""")
    pytester.runpytest_subprocess().assert_outcomes(passed=4)
