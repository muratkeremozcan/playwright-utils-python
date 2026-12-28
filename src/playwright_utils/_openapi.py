"""Resolve an OpenAPI response schema entirely within one document."""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any
from urllib.parse import unquote, urldefrag, urljoin

from ._json import MISSING

Path = tuple[str, ...]
_DOCUMENT = "https://openapi.invalid/document"
_DATA = frozenset({"example", "examples", "enum", "const", "default", "description"})
_NAME_MAPS = frozenset(
    {"properties", "patternProperties", "dependentSchemas", "$defs", "definitions"}
)
_DOCUMENT_MAPS = _NAME_MAPS | frozenset(
    {
        "paths",
        "schemas",
        "responses",
        "content",
        "headers",
        "requestBodies",
        "webhooks",
    }
)


class OpenApiError(ValueError):
    """The document or a referenced schema is invalid."""


class OpenApiGap(OpenApiError):
    """The requested response is undocumented."""


def pointer(path: tuple[Any, ...]) -> str:
    return "".join("/" + str(part).replace("~", "~0").replace("/", "~1") for part in path)


def _lookup(node: Any, parts: Path) -> Any:
    for part in parts:
        if isinstance(node, dict) and part in node:
            node = node[part]
        elif (
            isinstance(node, list)
            and re.fullmatch(r"0|[1-9][0-9]*", part)
            and int(part) < len(node)
        ):
            node = node[int(part)]
        else:
            return MISSING
    return node


def _walk(
    node: Any, path: Path = (), *, named: bool = False
) -> Iterator[tuple[Path, dict[str, Any]]]:
    if isinstance(node, dict):
        if not named:
            yield path, node
        for key, value in node.items():
            if named or key not in _DATA:
                yield from _walk(value, (*path, key), named=not named and key in _DOCUMENT_MAPS)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _walk(value, (*path, str(index)))


class OpenApiDocument:
    def __init__(self, document: dict[str, Any]) -> None:
        self.document = document
        version = str(document.get("openapi", ""))
        match = re.fullmatch(r"3\.(\d+)(?:\.\d+)?(?:[-+][\w.-]+)?", version)
        self.swagger = not version and str(document.get("swagger")) == "2.0"
        if match is None and not self.swagger:
            raise OpenApiError("Unsupported OpenAPI or Swagger version")
        self.modern = match is not None and int(match[1]) >= 1
        self.bases: dict[Path, str] = {}
        self.resources: dict[str, Path] = {_DOCUMENT: ()}
        self.anchors: dict[tuple[str, str], Path] = {}
        self.references: dict[Path, Path] = {}
        nodes = list(_walk(document))
        for path, node in nodes:
            base = self._base(path[:-1])
            if self.modern and isinstance(node.get("$id"), str):
                base = urldefrag(urljoin(base, node["$id"])).url
                self.resources.setdefault(base, path)
            self.bases[path] = base
            if self.modern and isinstance(node.get("$anchor"), str):
                self.anchors.setdefault((base, node["$anchor"]), path)
        for path, node in nodes:
            if "$dynamicRef" in node:
                raise OpenApiError("OpenAPI $dynamicRef is unsupported")
            if "$ref" in node:
                self.references[path] = self._resolve(node["$ref"], self.bases[path])

    def _base(self, path: Path) -> str:
        while path and path not in self.bases:
            path = path[:-1]
        return self.bases.get(path, _DOCUMENT)

    def _resolve(self, ref: Any, base: str) -> Path:
        if not isinstance(ref, str):
            raise OpenApiError("$ref must be a string")
        location, fragment = urldefrag(ref)
        uri = urljoin(base, location) if location else base
        if uri not in self.resources:
            raise OpenApiError(f"Unsupported $ref {ref!r}. References must stay in the document")
        fragment = unquote(fragment)
        resource = self.resources[uri]
        path: Path | None = resource
        if fragment.startswith("/"):
            path = resource + tuple(
                token.replace("~1", "/").replace("~0", "~") for token in fragment[1:].split("/")
            )
        elif fragment:
            path = self.anchors.get((uri, fragment))
        if path is None or _lookup(self.document, path) is MISSING:
            raise OpenApiError(f"Unresolved $ref {ref!r}")
        return path

    def _follow(self, path: Path) -> Path:
        visited = set()
        while path in self.references:
            if path in visited:
                raise OpenApiError(f"Circular OpenAPI response reference at {pointer(path)}")
            visited.add(path)
            path = self.references[path]
        return path

    def response(self, path: str | None, method: str | None, status: int | None) -> Any:
        if not path or not method:
            raise OpenApiGap("The OpenAPI lookup needs a path and a method")
        path = path.partition("?")[0]
        paths = self.document.get("paths", {})
        if not isinstance(paths, dict):
            raise OpenApiError("OpenAPI paths must be an object")
        template = path if path in paths else _match_path(path, paths)
        if template is None:
            raise OpenApiGap(f"Path {path!r} is undocumented")
        path_item = self._follow(("paths", template))
        operation = (*path_item, method.lower())
        if not isinstance(_lookup(self.document, operation), dict):
            raise OpenApiGap(f"Method {method.upper()} is undocumented for {template!r}")
        responses_path = (*operation, "responses")
        responses = _lookup(self.document, responses_path)
        requested = (
            (str(status), f"{status // 100}XX", "default") if status is not None else ("default",)
        )
        if not isinstance(responses, dict):
            responses = {}
        codes = {key.upper(): key for key in responses}
        response_key = next(
            (codes[code.upper()] for code in requested if code.upper() in codes), None
        )
        label = f"{method.upper()} {template} {status}"
        if response_key is None:
            raise OpenApiGap(
                f"Status {status} is undocumented for {label} (documented: {', '.join(responses)})"
            )
        response_path = self._follow((*responses_path, response_key))
        schema_path = (
            (*response_path, "schema") if self.swagger else self._media_schema(response_path)
        )
        if schema_path is None:
            raise OpenApiGap(f"No JSON response schema is documented for {label}")
        selected = _lookup(self.document, schema_path)
        if selected is MISSING:
            raise OpenApiGap(f"No JSON response schema is documented for {label}")
        if not isinstance(selected, (dict, bool)):
            raise OpenApiError(f"Invalid JSON response schema for {label}")
        return self._bundle(schema_path)

    def _media_schema(self, response_path: Path) -> Path | None:
        content = _lookup(self.document, (*response_path, "content"))
        if not isinstance(content, dict):
            return None
        media = {key.lower(): key for key in content}
        json_types = sorted(key for key in media if key.endswith("+json"))
        for key in ("application/json", *json_types, "application/*", "*/*"):
            if key in media:
                path = (*response_path, "content", media[key], "schema")
                if _lookup(self.document, path) is not MISSING:
                    return path
        return None

    def _bundle(self, selected: Path) -> dict[str, Any]:
        definitions: dict[str, Any] = {}
        names: dict[Path, str] = {}

        def add(path: Path) -> str:
            if path not in names:
                name = f"schema{len(names)}"
                names[path] = name
                raw = _lookup(self.document, path)
                if not isinstance(raw, (dict, bool)):
                    raise OpenApiError(f"Reference at {pointer(path)} must point to a schema")
                definitions[name] = convert(raw, path)
            return "#/$defs/" + names[path]

        def convert(value: Any, path: Path, *, named: bool = False) -> Any:
            if isinstance(value, list):
                return [convert(child, (*path, str(i))) for i, child in enumerate(value)]
            if not isinstance(value, dict):
                return value
            result = {}
            for key, child in value.items():
                if named:
                    result[key] = convert(child, (*path, key))
                elif key == "$ref":
                    result[key] = add(self.references[path])
                elif key in _DATA:
                    result[key] = child
                elif key not in {"$id", "$anchor", "$schema"}:
                    result[key] = convert(child, (*path, key), named=key in _NAME_MAPS)
            return result if self.modern or named else _modernize(result)

        entry = add(selected)
        return {"$ref": entry, "$defs": definitions}


def _match_path(path: str, paths: dict[str, Any]) -> str | None:
    candidates = []
    for template in paths:
        parts = re.split(r"(\{[^{}]+\})", template)
        expression = "".join(
            "[^/]+" if index % 2 else re.escape(part) for index, part in enumerate(parts)
        )
        if re.fullmatch(expression, path):
            literal_length = sum(map(len, parts[::2]))
            candidates.append((-literal_length, template))
    return min(candidates)[1] if candidates else None


def _modernize(schema: dict[str, Any]) -> dict[str, Any]:
    for bound, exclusive in (("minimum", "exclusiveMinimum"), ("maximum", "exclusiveMaximum")):
        if isinstance(schema.get(exclusive), bool):
            enabled = schema.pop(exclusive)
            if enabled and bound in schema:
                schema[exclusive] = schema.pop(bound)
    if schema.pop("nullable", None) is True:
        if isinstance(schema.get("type"), str):
            schema["type"] = [schema["type"], "null"]
            if isinstance(schema.get("enum"), list) and None not in schema["enum"]:
                schema["enum"] = [*schema["enum"], None]
        elif "type" not in schema and not isinstance(schema.get("enum"), list):
            return {"anyOf": [schema, {"type": "null"}]}
    return schema
