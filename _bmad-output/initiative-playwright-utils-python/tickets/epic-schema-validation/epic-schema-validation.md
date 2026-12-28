---
type: epic
title: "Tests validate responses against schemas"
parent: initiative-playwright-utils-python
covers: ["CAP-4"]
companions: [_bmad-output/initiative-playwright-utils-python/contracts.md]
refined: true
---

# Epic 4. Tests validate responses against schemas

A test author proves a response matches its contract in one chained call and reads exactly which field broke it.

| Story | Outcome | Status |
| --- | --- | --- |
| [4.1](tickets/story-bodies-are-validated-against-json-schema-and-shape.md) | Bodies are validated against JSON Schema and shape | Implemented |
| [4.2](tickets/story-responses-are-checked-against-openapi-in-one-chain.md) | Responses are checked against OpenAPI in one chain | Implemented |

## Requirements

- **E04-REQ-01 Schema sources**. The validator shall accept a schema as an object, a JSON file or a YAML file.
- **E04-REQ-02 All errors**. IF a body breaks several rules, THEN the validator shall report every violation with its JSON path.
- **E04-REQ-03 Throw mode**. IF validation fails in the default mode, THEN the validator shall throw `ValidationError` carrying the result.
- **E04-REQ-04 Return mode**. WHERE return mode is set, the validator shall return the failed result without throwing.
- **E04-REQ-05 Shape values**. WHEN a shape is given, the validator shall compare each listed field with its expected value.
- **E04-REQ-06 Shape functions**. WHEN a shape field holds a predicate, the validator shall apply it to the actual value.
- **E04-REQ-07 Missing file**. IF a schema file does not exist, THEN the validator shall fail with the resolved path in the message.
- **E04-REQ-08 Missing library**. IF the optional schema library is absent, THEN the validator shall name the dependency to add.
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
