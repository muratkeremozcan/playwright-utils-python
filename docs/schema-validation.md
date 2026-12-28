# Schema validation

Install the `schema` extra to validate JSON Schema or Swagger/OpenAPI responses
from an object, a JSON file, or a YAML file.

```python
from playwright_utils.schema import Shape, ValidateSchemaOptions, ValidationMode, validate_schema

shape = Shape().field("status", 200).matching("id", int, lambda value: value > 0)
result = validate_schema(
    {"type": "object", "required": ["id"], "properties": {"id": {"type": "integer"}}},
    {"id": 7, "status": 200},
    ValidateSchemaOptions(shape=shape, mode=ValidationMode.RETURN),
)
assert result.success
```

Shape mappings assert selected fields recursively. Lists specified as field
values are compared as complete values. Null and missing values have separate
results. Predicates receive `None` for missing fields.

```python
from playwright_utils.schema import ValidateSchemaOptions

options = ValidateSchemaOptions.at("/movies/42", "GET", 200, strict=True)
response = api_request.get("/movies/42").send().validate_schema("openapi.yml", options)
```

Chained validation checks the original wire payload, including fields omitted
by a typed decoder. Read the last result from `response.validation_result`.

The exact OpenAPI path wins. A template with the most literal text wins among
matching templates. The lookup ignores the query string. It tries the exact
status, a range such as `4XX`, then `default`. It prefers
`application/json`, then `+json`, `application/*`, and `*/*`.

Strict mode fails on a missing path, method, status, or response schema.
Permissive mode logs these lookup gaps and validates a numeric `status` field.
Malformed documents and broken references fail in both modes. All OpenAPI
references stay within the supplied document, including recursion. OpenAPI 3.1+
also supports embedded `$id` and `$anchor`. Use ordinary `$ref` for
recursion. Swagger 2.0 and OpenAPI 3.0 handle `nullable` and legacy exclusive
bounds. OpenAPI 3.1+ uses JSON Schema 2020-12 semantics.

A standalone JSON Schema defaults to draft 2020-12. Use `$schema` to pick a
supported draft. `format` serves as an annotation. Use a pattern or a shape
predicate for additional checks.

`ValidationError.result.errors` exposes the JSON Pointer, message, expected
value and actual value. Return mode exposes the same errors programmatically.
The `schema_validator` fixture provides a `SchemaValidator` instance.
