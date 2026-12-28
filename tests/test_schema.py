from pathlib import Path

import pytest

from playwright_utils.schema import (
    Shape,
    ValidateSchemaOptions,
    ValidationError,
    ValidationMode,
    validate_schema,
)

DATA = Path(__file__).parent / "data" / "schema"


def contract(schema, version="3.1.0"):
    return {
        "openapi": version,
        "paths": {
            "/things/{id}": {
                "get": {
                    "responses": {
                        "2XX": {"content": {"application/problem+json": {"schema": schema}}},
                        "default": {"content": {"application/json": {"schema": {"type": "null"}}}},
                    }
                }
            }
        },
    }


@pytest.mark.parametrize("file", ["movie.json", "movie.yaml"])
def test_schema_files_return_all_failures(file):
    schema = DATA / file
    options = ValidateSchemaOptions(mode=ValidationMode.RETURN)
    result = validate_schema(schema, {"id": "wrong", "name": 4, "year": "now"}, options)
    assert not result.success
    assert len(result.errors) >= 2
    with pytest.raises(ValidationError) as failure:
        validate_schema(schema, {"id": "wrong", "name": 4, "year": "now"})
    assert failure.value.result == result


def test_shape_partial_fields_numeric_equality_and_missing():
    body = {"status": 200, "data": {"name": "Dune", "year": 2021, "extra": True}}
    shape = (
        Shape()
        .field("status", 200.0)
        .field("data", Shape().matching("year", int, lambda year: year > 2000))
    )
    assert validate_schema(True, body, ValidateSchemaOptions(shape=shape)).success
    bad = {"data": {"name": None, "absent": None}}
    result = validate_schema(
        True, body, ValidateSchemaOptions(shape=bad, mode=ValidationMode.RETURN)
    )
    assert {error.path for error in result.errors} == {"/data/name", "/data/absent"}


def test_recursive_refs_embedded_ids_and_anchors():
    document = contract({"$ref": "tree#node"})
    document["components"] = {
        "schemas": {
            "Tree": {
                "$id": "tree",
                "$anchor": "node",
                "type": "object",
                "properties": {
                    "value": {"type": "integer"},
                    "next": {"anyOf": [{"$ref": "#node"}, {"type": "null"}]},
                },
            }
        }
    }
    options = ValidateSchemaOptions.at("/things/3", "get", 202, strict=True)
    assert validate_schema(
        document, {"value": 1, "next": {"value": 2, "next": None}}, options
    ).success
    with pytest.raises(ValidationError, match="/next"):
        validate_schema(document, {"value": 1, "next": {"value": "bad"}}, options)


def test_broken_unused_reference_and_remote_references_fail():
    document = contract({"type": "object"})
    document["components"] = {
        "schemas": {"Unused": {"$ref": "https://example.invalid/remote.json"}}
    }
    with pytest.raises(ValidationError, match="must stay in the document"):
        validate_schema(document, {}, ValidateSchemaOptions.at("/things/7", "GET", 200))
    with pytest.raises(ValidationError):
        validate_schema({"$ref": "https://example.invalid/remote.json"}, {})


@pytest.mark.parametrize("version", ["3.0.0", "3.1.0"])
def test_openapi_nullable_and_legacy_bounds(version):
    schema = {"type": "integer", "enum": [3], "nullable": True}
    document = contract(schema, version)
    options = ValidateSchemaOptions.at(
        "/things/7", "GET", 200, strict=True, mode=ValidationMode.RETURN
    )
    assert validate_schema(document, None, options).success == (version == "3.0.0")
    assert validate_schema(document, 3, options).success
    assert not validate_schema(document, 2, options).success


def test_strict_gaps_and_fallback():
    document = contract({"type": "array"})
    assert validate_schema(document, {"status": 500}).success
    with pytest.raises(ValidationError, match="undocumented"):
        validate_schema(
            document, {"status": 200}, ValidateSchemaOptions.at("/missing", "GET", 200, strict=True)
        )
    assert validate_schema(
        document, None, ValidateSchemaOptions.at("/things/1", "GET", 404)
    ).success


def test_default_response_follows_reference_objects():
    document = contract({"type": "array"})
    document["paths"]["/things/{id}"]["get"]["responses"]["default"] = {
        "$ref": "#/components/responses/Fallback"
    }
    document["components"] = {
        "responses": {
            "Fallback": {
                "content": {
                    "application/json": {"schema": {"$ref": "#/components/schemas/Message"}}
                }
            }
        },
        "schemas": {"Message": {"type": "string"}},
    }
    options = ValidateSchemaOptions.at("/things/1", "GET", 404, strict=True)
    assert validate_schema(document, "missing", options).success


@pytest.mark.parametrize("file", ["openapi.json", "openapi.yml", "movies-nested-refs.openapi.yml"])
def test_reference_contract_variants(file):
    options = ValidateSchemaOptions.at("/movies/42", "GET", 200, strict=True)
    body = {
        "status": 200,
        "data": {
            "id": 42,
            "name": "Dune",
            "year": 2021,
            "rating": 8.0,
            "director": "Denis Villeneuve",
        },
    }
    assert validate_schema(DATA / file, body, options).success
