---
id: 2
type: "story"
title: "Version one is public"
parent: "epic-release"
covers: ["E11-REQ-07", "E11-REQ-08", "E11-REQ-09"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: [1, 3, 4, "1.3"]
refined: true
hitl: true
risk: "high"
---

# 11.2 Version one is public

Version one is public.

## Acceptance criteria

- **E11-REQ-07 Tagged release**. A maintainer-approved release tag publishes the verified distributions and PyPI Trusted Publishing attestations.
- **E11-REQ-08 Tested release**. IF any check fails on the tagged commit, THEN CI shall publish nothing.
- **E11-REQ-09 Release notes**. WHEN a version is published, the release workflow shall create notes from Conventional Commits.

## Verification

On maintainer approval of `v1.0.0`, the configured release pipeline publishes that version. Verify it using a clean PyPI install.

## Status

Pending approved publication.
