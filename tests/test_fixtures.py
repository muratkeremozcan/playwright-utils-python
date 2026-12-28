def test_api_auth_and_webhooks_share_one_test_without_sharing_contexts(pytester, http_stub):
    base, calls, replies = http_stub
    replies.extend(
        [
            (200, "application/json", {"requests": []}),
            (200, "application/json", {"token": "test-token"}),
            (200, "application/json", {"status": "ready"}),
            (
                200,
                "application/json",
                {
                    "requests": [
                        {
                            "id": "delivery",
                            "request": {
                                "url": "/delivery",
                                "method": "POST",
                                "body": '{"ready": true}',
                                "loggedDate": 1000,
                            },
                        }
                    ]
                },
            ),
            (200, "application/json", {}),
        ]
    )
    pytester.makeini(f"[pytest]\nplaywright_utils_base_url = {base}\n")
    pytester.makeconftest("""
import pytest

from playwright_utils.auth import AuthProvider, AuthSession, StorageState
from playwright_utils.webhook import WireMockWebhookProvider

class Provider(AuthProvider):
    def login(self, context):
        token = context.request.get("/login").json()["token"]
        return StorageState.of_cookie("token", token, "127.0.0.1")

    def extract_token(self, state):
        return state.cookie("token")

    def is_expired(self, token):
        return False

@pytest.fixture
def auth_session(tmp_path):
    return AuthSession(Provider(), storage_dir=tmp_path)

@pytest.fixture
def webhook_provider():
    return WireMockWebhookProvider
""")
    pytester.makepyfile("""
from playwright_utils.webhook import WebhookTemplate

def test_composition(api_request, webhooks, auth_token):
    assert auth_token == "test-token"
    assert api_request.get("/health").send().body == {"status": "ready"}
    assert webhooks.wait_for(WebhookTemplate("ready").match_field("ready", True)).id == "delivery"
""")
    pytester.runpytest_subprocess().assert_outcomes(passed=1)
    assert [path for _, path, _, _ in calls] == [
        "/__admin/requests",
        "/login",
        "/health",
        "/__admin/requests",
        "/__admin/requests",
    ]
