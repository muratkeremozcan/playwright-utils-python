---
id: 2
type: "story"
title: "Responses are checked against OpenAPI in one chain"
parent: "epic-schema-validation"
covers: ["E04-REQ-09", "E04-REQ-10", "E04-REQ-11", "E04-REQ-12", "E04-REQ-13", "E04-REQ-14", "E04-REQ-15", "E04-REQ-16", "E04-REQ-17", "E04-REQ-18", "E04-REQ-19", "E04-REQ-20"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: [1, "3.1"]
refined: true
hitl: false
risk: "high"
---

# 4.2 Responses are checked against OpenAPI in one chain

Responses are checked against OpenAPI in one chain.

## Acceptance criteria

- **E04-REQ-09 Chained call**. A chained validate_schema call validates the original response payload, retains the result, and returns the response.
- **E04-REQ-10 Injected validator**. The pytest schema_validator fixture supplies a standalone validator.
- **E04-REQ-11 Operation lookup**. WHEN path, method and status are given, the validator shall use that documented response schema.
- **E04-REQ-12 Lenient fallback**. IF a lenient lookup finds no schema, THEN the validator shall warn and require only a numeric `status`.
- **E04-REQ-13 Strict inputs**. IF strict mode lacks a path or method, THEN the validator shall fail with the missing input's name.
- **E04-REQ-14 Strict gaps**. IF strict mode finds no path, method, status or JSON schema, THEN the validator shall fail with a description of the gap.
- **E04-REQ-15 Templated paths**. The validator shall match a concrete path to its templated path.
- **E04-REQ-16 Status ranges**. The validator shall try the exact status, then its range, then `default`.
- **E04-REQ-17 Nested references**. WHILE strict mode is on, the validator shall resolve local references at any depth, including recursive schemas.
- **E04-REQ-18 Unsupported references**. IF strict mode meets a remote or unresolved reference, THEN the validator shall fail and name it.
- **E04-REQ-19 Version rules**. The validator shall apply OpenAPI 3.0 `nullable` and OpenAPI 3.1 JSON Schema 2020-12 rules.
- **E04-REQ-20 Input untouched**. The validator shall leave the caller's spec object unchanged.

## Verification

`tests/test_api.py` and `tests/test_schema.py` check original wire fields, nested refs, strict gaps, version rules and results attached to the response.

## Status

Implemented.
