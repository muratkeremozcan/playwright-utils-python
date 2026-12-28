---
id: 1
type: "story"
title: "Bodies are validated against JSON Schema and shape"
parent: "epic-schema-validation"
covers: ["E04-REQ-01", "E04-REQ-02", "E04-REQ-03", "E04-REQ-04", "E04-REQ-05", "E04-REQ-06", "E04-REQ-07", "E04-REQ-08"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: ["1.1"]
refined: true
hitl: false
risk: "medium"
---

# 4.1 Bodies are validated against JSON Schema and shape

Bodies are validated against JSON Schema and shape.

## Acceptance criteria

- **E04-REQ-01 Schema sources**. The validator shall accept a schema as an object, a JSON file or a YAML file.
- **E04-REQ-02 All errors**. IF a body breaks several rules, THEN the validator shall report every violation with its JSON path.
- **E04-REQ-03 Throw mode**. IF validation fails in the default mode, THEN the validator shall throw `ValidationError` carrying the result.
- **E04-REQ-04 Return mode**. WHERE return mode is set, the validator shall return the failed result without throwing.
- **E04-REQ-05 Shape values**. WHEN a shape is given, the validator shall compare each listed field with its expected value.
- **E04-REQ-06 Shape functions**. WHEN a shape field holds a predicate, the validator shall apply it to the actual value.
- **E04-REQ-07 Missing file**. IF a schema file does not exist, THEN the validator shall fail with the resolved path in the message.
- **E04-REQ-08 Missing library**. IF the optional schema library is absent, THEN the validator shall name the dependency to add.

## Verification

`tests/test_schema.py` checks JSON/YAML input, all failure paths, both modes and partial shapes.

## Status

Implemented.
