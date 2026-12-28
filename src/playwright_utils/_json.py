"""Shared JSON value handling."""

from __future__ import annotations

from typing import Any, TypeVar

from pydantic import TypeAdapter
from pydantic_core import to_jsonable_python

T = TypeVar("T")
MISSING = object()


def normalize(value: object) -> Any:
    return to_jsonable_python(value)


def decode_as(raw: bytes, body_type: type[T]) -> T:
    return TypeAdapter[T](body_type).validate_json(raw, strict=True)


def equal(left: Any, right: Any) -> bool:
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(equal(left[key], right[key]) for key in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            equal(a, b) for a, b in zip(left, right, strict=True)
        )
    if isinstance(left, bool) != isinstance(right, bool):
        return False
    return bool(left == right)


def partial(actual: Any, expected: Any) -> bool:
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(
            key in actual and partial(actual[key], value) for key, value in expected.items()
        )
    if isinstance(expected, list):
        return (
            isinstance(actual, list)
            and len(actual) == len(expected)
            and all(partial(a, b) for a, b in zip(actual, expected, strict=True))
        )
    return equal(actual, expected)
