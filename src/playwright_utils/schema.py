"""JSON Schema, OpenAPI and partial value assertions for response bodies."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Self, TypeAlias

from ._json import MISSING, equal, normalize
from ._openapi import OpenApiDocument, OpenApiGap, pointer
from .log import log

SchemaSource: TypeAlias = Path | str | Mapping[str, Any] | bool


class ValidationMode(Enum):
    THROW = "throw"
    RETURN = "return"


@dataclass(frozen=True)
class ValidateSchemaOptions:
    path: str | None = None
    method: str | None = None
    status: int | None = None
    strict: bool = False
    shape: Shape | Mapping[str, Any] | None = None
    mode: ValidationMode = ValidationMode.THROW

    @classmethod
    def at(cls, path: str, method: str, status: int, **options: Any) -> Self:
        return cls(path, method, status, **options)


@dataclass(frozen=True)
class ValidationErrorDetail:
    path: str
    message: str
    expected: Any = None
    actual: Any = None


@dataclass(frozen=True)
class ValidationResult:
    errors: tuple[ValidationErrorDetail, ...] = ()

    @property
    def success(self) -> bool:
        return not self.errors


class ValidationError(AssertionError):
    def __init__(self, result: ValidationResult) -> None:
        self.result = result
        lines = [f"Schema validation failed with {len(result.errors)} error(s):"]
        for error in result.errors:
            lines.append(
                f"  {error.path}: {error.message} (expected: {_display(error.expected)}, actual: {_display(error.actual)})"
            )
        super().__init__("\n".join(lines))


@dataclass(frozen=True)
class _Matcher:
    value_type: type[Any]
    predicate: Callable[[Any], bool]


@dataclass
class Shape:
    """A partial object assertion with optional predicates."""

    _fields: dict[str, Any] = field(default_factory=dict)

    def field(self, name: str, value: Any) -> Self:
        self._fields[name] = value
        return self

    def matching(self, name: str, value_type: type[Any], predicate: Callable[[Any], bool]) -> Self:
        self._fields[name] = _Matcher(value_type, predicate)
        return self


def _display(value: Any) -> str:
    if value is MISSING:
        return "missing"
    text = json.dumps(value, default=str, ensure_ascii=False)
    return text if len(text) <= 200 else text[:197] + "..."


def _shape_errors(
    actual: Any, expected: Any, path: tuple[str, ...] = ()
) -> list[ValidationErrorDetail]:
    location = pointer(path) or "root"
    if isinstance(expected, _Matcher):
        value = None if actual is MISSING else actual
        compatible = value is None or (
            isinstance(value, expected.value_type)
            and (not isinstance(value, bool) or expected.value_type is bool)
        )
        try:
            if compatible and expected.predicate(value):
                return []
        except Exception:
            pass
        return [
            ValidationErrorDetail(
                location, "Shape predicate failed", expected.value_type.__name__, actual
            )
        ]
    if isinstance(expected, Shape):
        expected = expected._fields
    elif not isinstance(expected, Mapping):
        expected = normalize(expected)
    if isinstance(expected, Mapping) and isinstance(actual, dict):
        return [
            error
            for key, value in expected.items()
            for error in _shape_errors(actual.get(key, MISSING), value, (*path, key))
        ]
    if equal(actual, expected):
        return []
    expected_value = "object" if isinstance(expected, Mapping) else expected
    return [ValidationErrorDetail(location, "Shape value differs", expected_value, actual)]


def _load(source: SchemaSource) -> Any:
    if isinstance(source, (str, Path)):
        path = Path(source).resolve()
        match path.suffix.lower():
            case ".json":
                return json.loads(path.read_text(encoding="utf-8"))
            case ".yaml" | ".yml":
                try:
                    import yaml
                except ImportError as error:
                    raise ValueError("Install playwright-utils-python[schema] for YAML") from error
                return normalize(yaml.safe_load(path.read_text(encoding="utf-8")))
            case _:
                raise ValueError(f"Expected .json, .yaml or .yml: {path}")
    return normalize(source)


def _schema_errors(schema: Any, body: Any) -> list[ValidationErrorDetail]:
    try:
        from jsonschema import Draft202012Validator, validators
        from referencing import Registry
    except ImportError as error:
        raise ValueError("Install playwright-utils-python[schema] for schema validation") from error
    if not isinstance(schema, (dict, bool)):
        raise ValueError("JSON Schema must be an object or a boolean")
    validator_type = validators.validator_for(schema, default=Draft202012Validator)
    if isinstance(schema, dict):
        validator_type.check_schema(schema)
    validator = validator_type(schema, registry=Registry())
    return [
        ValidationErrorDetail(
            pointer(tuple(error.absolute_path)) or "root",
            error.message,
            error.validator_value,
            error.instance,
        )
        for error in sorted(
            validator.iter_errors(body), key=lambda error: pointer(tuple(error.absolute_path))
        )
    ]


class SchemaValidator:
    """Validate a body against JSON Schema or one response from an OpenAPI contract."""

    def validate_schema(
        self, source: SchemaSource, body: Any, options: ValidateSchemaOptions | None = None
    ) -> ValidationResult:
        options = options or ValidateSchemaOptions()
        try:
            schema = _load(source)
            actual = body if body is MISSING else normalize(body)
            if isinstance(schema, dict) and ("openapi" in schema or "swagger" in schema):
                try:
                    schema = OpenApiDocument(schema).response(
                        options.path, options.method, options.status
                    )
                except OpenApiGap as gap:
                    if options.strict:
                        raise
                    log.warning(str(gap))
                    schema = {
                        "type": "object",
                        "properties": {"status": {"type": "number"}},
                        "required": ["status"],
                    }
            elif options.strict or any(
                value is not None for value in (options.path, options.method, options.status)
            ):
                raise ValueError("OpenAPI lookup options require an OpenAPI document")
            errors = (
                [
                    ValidationErrorDetail(
                        "root", "Response body is empty or unreadable", actual=MISSING
                    )
                ]
                if actual is MISSING
                else _schema_errors(schema, actual)
            )
            if options.shape is not None:
                errors.extend(_shape_errors(actual, options.shape))
        except Exception as error:
            errors = [ValidationErrorDetail("schema", str(error))]
        result = ValidationResult(tuple(errors))
        if errors and options.mode is ValidationMode.THROW:
            raise ValidationError(result)
        return result


def validate_schema(
    source: SchemaSource, body: Any, options: ValidateSchemaOptions | None = None
) -> ValidationResult:
    """Validate a body using the stateless default validator."""
    return SchemaValidator().validate_schema(source, body, options)
