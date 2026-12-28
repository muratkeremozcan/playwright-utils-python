---
id: 3
type: "story"
title: "A single PR gate reports the required verdict"
parent: "epic-project-foundation"
covers: ["E01-REQ-22", "E01-REQ-23"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: [2]
refined: true
hitl: false
risk: "medium"
---

# 1.3 A single PR gate reports the required verdict

A pinned PR Gate watches checks for the pull request head and reports the required gate status.

## Acceptance criteria

- **E01-REQ-22 Verdict**. Publish one gate status for the pull request head across relevant workflow runs.
- **E01-REQ-23 Required status**. Document the hosted setup and how to mark the gate status required.

## Verification

Run actionlint locally. Verify the gate on GitHub and require the gate status in default-branch rules.

## Status

Implemented locally. Hosted setup pending.
