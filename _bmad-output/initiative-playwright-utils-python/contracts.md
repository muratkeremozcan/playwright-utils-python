# Shared contracts

## Invariants

1. **INV-1 API scope.** Playwright API request contexts are the library's transport.
2. **INV-2 Project scope.** The Python project contains library and consumer
   verification. The sample backend and application E2E suite live in the Java work.
3. **INV-3 Independent checks.** The library tests need no browser download or
   running sample service. Docker compatibility tests start their own providers.
4. **INV-4 Ownership.** Test and document behavior changes next to the owning
   feature. Keep generated lockfiles under their package managers.
5. **INV-5 Parallel safety.** Reuse the driver within each thread and isolate each
   request context. Auth state is serialized per environment and user.
6. **INV-6 Quality gate.** Run `make check` before calling in-scope work complete.

| Module | Stories |
| --- | --- |
| Build, pytest plugin and request lifetime | 1.1, 1.2, 1.3 |
| `log` | 2.1 |
| `api` | 3.1, 3.2, 4.2 |
| `schema` | 4.1, 4.2 |
| `recurse` and `webhook` | 5.1, 5.2, 5.3 |
| `auth` | 6.1, 6.2 |
| `files` | 7.1 |
| `burnin` | 8.1, 8.2 |
| Consumer, distribution, release and docs | 11.1, 11.2, 11.3, 11.4 |

## Entry points

Use `make check` to run the complete local gate, `make fix` to apply format
and lint fixes, and `make format lint test` for the source checks. Use
`make build`, `make consumer` and `make docs` for distribution and docs
verification. `make test-docker` covers external mock server compatibility.
`make burn-in` uses affected pytest modules and stores JUnit reports.

The distribution is `playwright-utils-python`, with import root
`playwright_utils`. Core utilities work as plain Python. Pytest fixtures opt
into the same APIs with test-scoped ownership. The `schema`, `files` and
`pytest` extras load only the functionality a consumer needs. Times are in
seconds at the public Python boundary.
