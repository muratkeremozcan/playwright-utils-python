"""Check that the webhook adapters work with the real current and legacy journals."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen
from uuid import uuid4

import pytest

from playwright_utils.api import api_request_context
from playwright_utils.recurse import RecurseOptions, RecurseTimeoutError, recurse
from playwright_utils.webhook import (
    CleanupStrategy,
    MockoonWebhookProvider,
    MockServerWebhookProvider,
    WebhookFilter,
    WebhookProvider,
    WebhookRegistry,
    WebhookRegistryOptions,
    WebhookTemplate,
    WebhookTimeoutError,
)

pytestmark = pytest.mark.docker

DATA_DIR = Path(__file__).parent / "data" / "webhook"
ADMIN_TOKEN = "docker-test-admin"


@dataclass(frozen=True)
class ProviderImage:
    image: str
    port: int
    admin_token: str | None = None

    @property
    def mockoon(self) -> bool:
        return self.image.startswith("mockoon/")


@dataclass(frozen=True)
class JournalServer:
    base_url: str
    provider: WebhookProvider

    def send(self, body: int | bytes) -> None:
        payload = (
            json.dumps({"id": body, "name": "Dune"}).encode() if isinstance(body, int) else body
        )
        request = Request(
            f"{self.base_url}/webhooks",
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=5) as response:
            assert response.status == 201

    def registry(self, cleanup: CleanupStrategy = CleanupStrategy.FULL_RESET) -> WebhookRegistry:
        return WebhookRegistry(
            self.provider,
            WebhookRegistryOptions(timeout=0.5, interval=0.05, cleanup=cleanup),
        )


def docker(*args: str, check: bool = True, timeout: int = 180) -> str:
    return subprocess.run(
        ["docker", *args], capture_output=True, text=True, check=check, timeout=timeout
    ).stdout.strip()


def docker_run_args(image: ProviderImage) -> list[str]:
    if not image.mockoon:
        return ["--env", "MOCKSERVER_MAX_LOG_ENTRIES=100", image.image]
    routes = (DATA_DIR / "mockoon-routes.json").resolve()
    args = [
        "--mount",
        f"type=bind,src={routes},dst=/tmp/webhooks.json,readonly",
        image.image,
        "--data",
        "/tmp/webhooks.json",
        "--max-transaction-logs",
        "30",
    ]
    if image.admin_token is not None:
        args.extend(("--admin-api-token", image.admin_token))
    return args


def wait_for_admin(base_url: str, image: ProviderImage) -> None:
    path = "/mockoon-admin/logs?limit=1" if image.mockoon else "/mockserver/status"
    method = "GET" if image.mockoon else "PUT"
    headers = {"Authorization": f"Bearer {image.admin_token}"} if image.admin_token else {}
    request = Request(base_url + path, method=method, headers=headers)

    def ready() -> bool:
        try:
            with urlopen(request, timeout=0.5) as response:
                return response.status == 200
        except (URLError, TimeoutError, ConnectionError):
            return False

    recurse(ready, bool, RecurseOptions(timeout=45, interval=0.15))


@pytest.fixture(
    scope="module",
    params=[
        ProviderImage("mockserver/mockserver:9.4.1", 1080),
        ProviderImage("mockserver/mockserver:5.15.0", 1080),
        ProviderImage("mockoon/cli:9.12.0", 3000, ADMIN_TOKEN),
        ProviderImage("mockoon/cli:9.5.0", 3000),
    ],
    ids=lambda image: image.image.rsplit(":", maxsplit=1)[-1],
)
def running_journal(request: pytest.FixtureRequest) -> Iterator[JournalServer]:
    image: ProviderImage = request.param
    name = f"playwright-utils-webhook-{uuid4().hex}"
    try:
        docker(
            "run",
            "--detach",
            "--name",
            name,
            "--publish",
            f"127.0.0.1::{image.port}",
            *docker_run_args(image),
        )
    except subprocess.CalledProcessError as error:
        docker("rm", "--force", name, check=False)
        pytest.fail(f"Could not start {image.image}: {error.stderr.strip()}")

    try:
        base_url = f"http://{docker('port', name, f'{image.port}/tcp')}"
        try:
            wait_for_admin(base_url, image)
        except RecurseTimeoutError:
            pytest.fail(
                f"{image.image} never became ready. Container logs:\n{docker('logs', name)}"
            )

        with api_request_context(base_url) as api:
            if image.mockoon:
                provider: WebhookProvider = MockoonWebhookProvider(
                    api, admin_token=image.admin_token
                )
            else:
                for method, path, status in (("POST", "/webhooks", 201), ("GET", "/health", 204)):
                    expectation = {
                        "httpRequest": {"method": method, "path": path},
                        "httpResponse": {"statusCode": status},
                    }
                    response = (
                        api.put("/mockserver/expectation").log_step(False).body(expectation).send()
                    )
                    assert response.status == 201
                provider = MockServerWebhookProvider(api)
            yield JournalServer(base_url, provider)
    finally:
        docker("rm", "--force", name, check=False)


@pytest.fixture
def journal(running_journal: JournalServer) -> JournalServer:
    running_journal.provider.reset()
    return running_journal


@dataclass(frozen=True)
class Movie:
    id: int
    name: str


def movie(id: int) -> WebhookTemplate[Movie]:
    return WebhookTemplate(f"movie {id}", Movie).match_field("id", id)


def test_waits_for_new_webhook_and_cleans_the_journal(journal: JournalServer) -> None:
    journal.send(7)
    older_id = journal.provider.list()[0].id

    with journal.registry() as registry:
        with pytest.raises(WebhookTimeoutError) as timeout:
            registry.wait_for(movie(7))
        assert timeout.value.total_received == 0

        journal.send(7)
        found = registry.wait_for(movie(7))
        assert found.body == Movie(7, "Dune")
        assert found.id != older_id
        assert found.method == "POST"
        assert found.url == "/webhooks"
        assert found.header("Content-Type") == "application/json"

    assert journal.provider.list() == []


def test_lists_non_json_with_received_webhooks_in_timeout(journal: JournalServer) -> None:
    with journal.registry() as registry:
        journal.send(b"not json")
        journal.send(7)

        assert registry.wait_for(movie(7)).body.id == 7
        with pytest.raises(WebhookTimeoutError, match="matched 0 of 2 received") as timeout:
            registry.wait_for(movie(8))
        assert any(
            item.raw_body == "not json" and not item.json
            for item in timeout.value.received_webhooks
        )


def test_filters_by_time_method_and_url(journal: JournalServer) -> None:
    journal.send(7)
    with urlopen(f"{journal.base_url}/health", timeout=5) as response:
        assert response.status == 204

    items = journal.provider.list()
    assert len(items) == 2
    get = next(item for item in items if item.method == "GET")
    post = next(item for item in items if item.method == "POST")
    assert journal.provider.list(WebhookFilter(method="get")) == [get]
    assert journal.provider.list(WebhookFilter(url_pattern="/webhooks$")) == [post]
    assert get in journal.provider.list(WebhookFilter(since=get.received_at))
    later = max(item.received_at for item in items) + timedelta(milliseconds=1)
    assert journal.provider.list(WebhookFilter(since=later)) == []


def test_identical_simultaneous_webhooks_keep_distinct_ids(journal: JournalServer) -> None:
    with ThreadPoolExecutor(max_workers=12) as pool:
        list(pool.map(journal.send, [7] * 12))
    before = {item.id for item in journal.provider.list()}

    journal.send(7)
    after = journal.provider.list()
    assert len(before) == 12
    assert len({item.id for item in after}) == len(after) == 13
    assert before.issubset(item.id for item in after)


def test_retains_ids_when_the_journal_overflows(journal: JournalServer) -> None:
    for id in range(10):
        journal.send(id)
    before = {item.raw_body: item.id for item in journal.provider.list()}
    assert len(before) == 10

    for id in range(10, 200):
        journal.send(id)
        after = {item.raw_body: item.id for item in journal.provider.list()}
        surviving = before.keys() & after.keys()
        if len(surviving) < len(before):
            break
    else:
        pytest.fail("The provider journal did not reach its configured limit")

    assert surviving
    assert all(before[body] == after[body] for body in surviving)


def test_matched_only_cleanup_preserves_the_request(journal: JournalServer) -> None:
    with journal.registry(CleanupStrategy.MATCHED_ONLY) as registry:
        journal.send(7)
        matched = registry.wait_for(movie(7))

    assert [item.id for item in journal.provider.list()] == [matched.id]


def test_reset_clears_journal_and_preserves_stub(journal: JournalServer) -> None:
    journal.send(7)
    assert len(journal.provider.list()) == 1

    journal.provider.reset()
    assert journal.provider.list() == []

    journal.send(8)
    assert journal.provider.list()[0].body == {"id": 8, "name": "Dune"}
