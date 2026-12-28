---
id: 3
type: "story"
title: "Verified Python distributions can be released from a tag"
parent: "epic-release"
covers: ["E11-REQ-10", "E11-REQ-11", "E11-REQ-12"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: [1]
refined: true
hitl: false
risk: "medium"
---

# 11.3 Verified Python distributions can be released from a tag

A release workflow builds and verifies a wheel and sdist before publishing via PyPI Trusted Publishing and GitHub Releases.

## Acceptance criteria

- **E11-REQ-10 Version guard**. Require the release tag to match project.version. Manual runs verify without publishing.
- **E11-REQ-11 Trusted Publishing**. Upload the tested distributions and attestations via the PyPI environment.
- **E11-REQ-12 GitHub release**. Attach the same artifacts and produce notes from Conventional Commits.

## Verification

Check the workflow with actionlint and validate both artifacts and the version guard locally. A hosted dry run verifies workflow execution.

## Status

Implemented locally. Hosted setup pending.
