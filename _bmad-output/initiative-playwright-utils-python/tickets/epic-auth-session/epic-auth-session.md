---
type: epic
title: "Tests reuse logins safely"
parent: initiative-playwright-utils-python
covers: ["CAP-6"]
companions: [_bmad-output/initiative-playwright-utils-python/contracts.md]
refined: true
---

# Epic 6. Tests reuse logins safely

A test author asks for a token by user and logs in once per user, even with parallel tests.

| Story | Outcome | Status |
| --- | --- | --- |
| [6.1](tickets/story-tokens-are-stored-and-reused-per-user.md) | Tokens are stored and reused per user | Implemented |
| [6.2](tickets/story-tests-receive-a-token-for-the-user-they-name.md) | Tests receive a token for the user they name | Implemented |

## Requirements

- **E06-REQ-01 Provider contract**. The library shall obtain environment, user, token extraction, expiry and login only through the provider interface.
- **E06-REQ-02 Provider missing**. If auth is requested without a provider, pytest identifies the auth_session fixture the consumer must configure.
- **E06-REQ-03 Storage layout**. The library shall store each token under `.auth/<environment>/<user>/storage-state.json` by default.
- **E06-REQ-04 Reuse**. WHILE a stored token is valid, the library shall return it without calling login.
- **E06-REQ-05 Renewal**. IF a stored token is expired or unreadable, THEN the library shall log in again and replace the file.
- **E06-REQ-06 Single login**. WHEN parallel tests request the same missing token, the library shall log in once.
- **E06-REQ-07 Safe writes**. IF another process holds the token file, THEN the library shall wait for it before reading or writing.
- **E06-REQ-08 Clear**. WHEN a caller clears a token, the library shall delete only that environment and user's token.
- **E06-REQ-09 Token parameter**. The pytest auth_token fixture supplies the default user's token.
- **E06-REQ-10 Named user**. The closest auth_user marker chooses the test's user. A named lookup or indirect parameter takes precedence.
- **E06-REQ-11 Two users**. Tests can use auth_token_for to obtain tokens for multiple users.
- **E06-REQ-12 Auth disabled**. When the auth_session_enabled marker disables auth, token fixtures return an empty string without resolving the provider.
- **E06-REQ-13 Environment**. The extension shall read the environment from `TEST_ENV` and default to `local`.
- **E06-REQ-14 Login failure**. IF the provider's login fails, THEN the pytest plugin shall fail the test with the environment and user.
