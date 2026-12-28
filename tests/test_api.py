from dataclasses import dataclass
from urllib.parse import parse_qs, urlsplit

import pytest

from playwright_utils.api import ApiNetworkError, ApiOperation, ApiRetryConfig, api_request_context
from playwright_utils.schema import ValidateSchemaOptions, ValidationError


@dataclass
class Movie:
    id: int
    title: str


@dataclass
class Filter:
    names: list[str | None]
    active: bool


@dataclass
class Query:
    filter: Filter
    page: int


def test_retries_transient_responses_and_decodes_typed_result(http_stub):
    base, calls, replies = http_stub
    replies.extend(
        [
            (503, "text/plain", "temporary"),
            (503, "text/plain", "temporary"),
            (200, "application/json", {"id": 7, "title": "Dune", "ignored": 0}),
        ]
    )
    with api_request_context(base) as api:
        response = api.get("/movies/7").retry(ApiRetryConfig(initial_delay=0)).send(Movie)
    assert response.status == 200
    assert response.body == Movie(7, "Dune")
    assert response.raw_body.startswith(b"{")
    assert len(calls) == 3


def test_operation_flattens_query_with_raw_overrides(http_stub):
    base, calls, replies = http_stub
    replies.append((201, "application/json", [{"id": 1, "title": "Arrival"}]))
    operation: ApiOperation[list[Movie], Movie, Query] = ApiOperation(
        "POST", "/movies", list[Movie]
    )
    with api_request_context(base) as api:
        response = (
            api.operation(operation)
            .body(Movie(1, "Arrival"))
            .header("x-request-id", "old")
            .header("X-Request-ID", "new")
            .param("page", 3)
            .query(Query(Filter(["first", None, "last"], True), 1))
            .send()
        )
    assert response.body == [Movie(1, "Arrival")]
    method, target, headers, raw = calls[0]
    assert method == "POST"
    assert parse_qs(urlsplit(target).query) == {
        "page": ["3"],
        "filter[names][0]": ["first"],
        "filter[names][2]": ["last"],
        "filter[active]": ["true"],
    }
    assert {key.lower(): value for key, value in headers.items()}["x-request-id"] == "new"
    assert b"Arrival" in raw


@pytest.mark.parametrize(
    ("status", "media", "raw", "wanted"),
    [
        (404, "application/problem+json", b'{"message":"missing"}', {"message": "missing"}),
        (200, "application/json", b"{wrong:", None),
        (200, "text/plain; charset=utf-8", b"ready", "ready"),
        (200, "application/octet-stream", b"\x00binary", None),
        (503, "application/json", b'{"message":"busy"}', {"message": "busy"}),
    ],
)
def test_response_content_and_unretried_status(http_stub, status, media, raw, wanted):
    base, calls, replies = http_stub
    replies.append((status, media, raw))
    with api_request_context(base) as api:
        result = api.get("/health").retry(ApiRetryConfig.none()).send()
    assert (result.status, result.body, result.raw_body) == (status, wanted, raw)
    assert len(calls) == 1


def test_network_error_counts_attempts_without_header_values():
    with api_request_context() as api:
        with pytest.raises(ApiNetworkError) as failure:
            api.get("unsupported-scheme://example.test").header("Cookie", "credential").retry(
                ApiRetryConfig(max_retries=1, initial_delay=0)
            ).send()
    assert failure.value.attempts == 2
    assert "credential" not in str(failure.value)
    assert failure.value.__cause__ is not None


def test_chained_openapi_checks_nested_error_path(http_stub):
    base, _, replies = http_stub
    contract = {
        "openapi": "3.1.0",
        "paths": {
            "/movies/{id}": {
                "get": {
                    "responses": {
                        "200": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "movie": {"$ref": "#/components/schemas/Movie"}
                                        },
                                    }
                                }
                            }
                        },
                    }
                }
            }
        },
        "components": {
            "schemas": {
                "Movie": {
                    "type": "object",
                    "properties": {"id": {"type": "integer"}},
                    "required": ["id"],
                }
            }
        },
    }
    options = ValidateSchemaOptions.at("/movies/42?source=stub", "GET", 200, strict=True)
    replies.extend(
        [
            (200, "application/json", {"movie": {"id": 42}}),
            (200, "application/json", {"movie": {"id": "bad"}}),
        ]
    )
    with api_request_context(base) as api:
        response = api.get("/movies/42").send()
        assert response.validate_schema(contract, options) is response
        with pytest.raises(ValidationError, match="/movie/id"):
            api.get("/movies/42").send().validate_schema(contract, options)


def test_chained_validation_retains_raw_fields_and_result(http_stub):
    from playwright_utils.schema import ValidationMode

    base, _, replies = http_stub
    replies.extend(
        [
            (200, "application/json", {"id": 1, "title": "Arrival", "contract_field": "present"}),
            (204, "application/json", b""),
        ]
    )
    extra = {"required": ["contract_field"], "type": "object"}
    with api_request_context(base) as api:
        response = api.get("/movie").send(Movie)
        assert response.body == Movie(1, "Arrival")
        assert response.validate_schema(extra).validation_result.success
        assert not response.validate_schema(
            {"required": ["missing"]}, ValidateSchemaOptions(mode=ValidationMode.RETURN)
        ).validation_result.success
        with pytest.raises(ValidationError, match="empty or unreadable"):
            api.get("/movie").send().validate_schema(True)


def test_type_checker_rejects_mismatched_operation_inputs(tmp_path):
    import subprocess
    import sys

    source = tmp_path / "operation.py"
    source.write_text("""
from playwright_utils.api import ApiOperation, ApiRequest

operation: ApiOperation[dict[str, str], str, dict[str, int]] = ApiOperation("GET", "/", dict[str, str])

def correct(api: ApiRequest) -> None:
    response = api.operation(operation).body("expected").query({"page": 2}).send()
    assert response.body is None or isinstance(response.body["result"], str)

def wrong(api: ApiRequest) -> None:
    api.operation(operation).body(3).query({"page": "two"})
""")
    result = subprocess.run(
        [sys.executable, "-m", "mypy", "--strict", "--no-error-summary", str(source)],
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    assert 'Argument 1 to "body"' in result.stdout
    assert "Dict entry" in result.stdout and "incompatible type" in result.stdout
