---
id: 1
type: "story"
title: "Tokens are stored and reused per user"
parent: "epic-auth-session"
covers: ["E06-REQ-01", "E06-REQ-02", "E06-REQ-03", "E06-REQ-04", "E06-REQ-05", "E06-REQ-06", "E06-REQ-07", "E06-REQ-08"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: ["1.1"]
refined: true
hitl: false
risk: "high"
---

# 6.1 Tokens are stored and reused per user

Tokens are stored and reused per user.

## Acceptance criteria

- **E06-REQ-01 Provider contract**. The library shall obtain environment, user, token extraction, expiry and login only through the provider interface.
- **E06-REQ-02 Provider missing**. If auth is requested without a provider, pytest identifies the auth_session fixture the consumer must configure.
- **E06-REQ-03 Storage layout**. The library shall store each token under `.auth/<environment>/<user>/storage-state.json` by default.
- **E06-REQ-04 Reuse**. WHILE a stored token is valid, the library shall return it without calling login.
- **E06-REQ-05 Renewal**. IF a stored token is expired or unreadable, THEN the library shall log in again and replace the file.
- **E06-REQ-06 Single login**. WHEN parallel tests request the same missing token, the library shall log in once.
- **E06-REQ-07 Safe writes**. IF another process holds the token file, THEN the library shall wait for it before reading or writing.
- **E06-REQ-08 Clear**. WHEN a caller clears a token, the library shall delete only that environment and user's token.

## Verification

`tests/test_auth.py` verifies 20 lookups share one login, cross-process reuse, refresh and clear.

## Status

Implemented.
