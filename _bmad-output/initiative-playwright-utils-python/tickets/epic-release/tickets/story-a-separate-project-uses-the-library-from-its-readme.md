---
id: 1
type: "story"
title: "A separate project uses the library from its README"
parent: "epic-release"
covers: ["E11-REQ-01", "E11-REQ-02", "E11-REQ-03", "E11-REQ-04", "E11-REQ-05", "E11-REQ-06"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: ["1.2", "2.1", "3.2", "4.2", "5.3", "6.2", "7.1", "8.2"]
refined: true
hitl: false
risk: "medium"
---

# 11.1 A separate project uses the library from its README

A separate project uses the library from its README.

## Acceptance criteria

- **E11-REQ-01 Local publish**. make build creates a wheel and source distribution locally, including package metadata.
- **E11-REQ-02 Lean dependencies**. The package declares JSON Schema, YAML, Excel, PDF and pytest as optional extras. CSV and ZIP use the standard library.
- **E11-REQ-03 Missing optional library**. IF a feature's optional library is absent, THEN that feature shall name the dependency to add.
- **E11-REQ-04 Consumer check**. CI checks separate isolated installs of the wheel and source distribution.
- **E11-REQ-05 Compiled examples**. The consumer compiles all Python examples and executes the exact README example.
- **E11-REQ-06 Migration table**. The docs map TypeScript and Java utilities to Python counterparts and document the API-only scope.

## Verification

`make consumer` builds and installs the wheel and sdist into isolated environments, executes the README example and compiles every Python docs example.

## Status

Implemented.
