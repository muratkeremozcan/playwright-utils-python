# Repository guidelines

This repository ships browserless API testing utilities for Playwright Python.
Keep implementation and library tests in `src/playwright_utils/` and `tests/`.
The maintainer's sample backend and application E2E suite are outside the Python scope.

- Use `make check` before reporting a change complete. It runs the locked build,
  lint, type checks, library tests, installed consumer, and docs build.
- Use `make test-docker` for changes to webhook providers and the container tests.
- Set up the repository hook with `./scripts/setup-hooks.sh`.
- Keep core imports independent of optional schema, XLSX, PDF and pytest libraries.
- Dispose of Playwright request contexts in their owning thread. Fixtures share
  the runtime and open a fresh context to isolate cookies.
- Keep auth state and credentials out of logs, test assets and commits.
- Update feature docs along with public behavior. Story IDs match the Java port.
- Write Conventional Commits so the release workflow can generate notes.
