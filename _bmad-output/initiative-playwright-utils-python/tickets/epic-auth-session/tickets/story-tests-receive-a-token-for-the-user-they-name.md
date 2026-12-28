---
id: 2
type: "story"
title: "Tests receive a token for the user they name"
parent: "epic-auth-session"
covers: ["E06-REQ-09", "E06-REQ-10", "E06-REQ-11", "E06-REQ-12", "E06-REQ-13", "E06-REQ-14"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: [1]
refined: true
hitl: false
risk: "medium"
---

# 6.2 Tests receive a token for the user they name

Tests receive a token for the user they name.

## Acceptance criteria

- **E06-REQ-09 Token parameter**. The pytest auth_token fixture supplies the default user's token.
- **E06-REQ-10 Named user**. The closest auth_user marker chooses the test's user. A named lookup or indirect parameter takes precedence.
- **E06-REQ-11 Two users**. Tests can use auth_token_for to obtain tokens for multiple users.
- **E06-REQ-12 Auth disabled**. When the auth_session_enabled marker disables auth, token fixtures return an empty string without resolving the provider.
- **E06-REQ-13 Environment**. The extension shall read the environment from `TEST_ENV` and default to `local`.
- **E06-REQ-14 Login failure**. IF the provider's login fails, THEN the pytest plugin shall fail the test with the environment and user.

## Verification

`tests/test_auth.py` checks default, marked, explicitly named and disabled tokens in pytest.

## Status

Implemented.
