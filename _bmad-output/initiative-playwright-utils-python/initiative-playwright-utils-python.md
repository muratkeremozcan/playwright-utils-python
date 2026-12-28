# Playwright Utils Python

Port the Java library and its testing workflows to Python. Preserve the
Java epic and story IDs so each feature can be tracked across the two versions.
The original TypeScript project supplies the upstream context.

## Scope

Epic 9 (sample backend) and Epic 10 (application E2E suite) remain in the Java
initiative. The Python work includes the library, its tests, a clean-install
consumer, CI, release automation and VitePress documentation.

| Epic | Outcome |
| --- | --- |
| 1 | [The repo builds and checks the Python library](tickets/epic-project-foundation/epic-project-foundation.md) |
| 2 | [Tests explain themselves through log](tickets/epic-logging/epic-logging.md) |
| 3 | [Tests call APIs in one typed line](tickets/epic-api-request/epic-api-request.md) |
| 4 | [Tests validate responses against schemas](tickets/epic-schema-validation/epic-schema-validation.md) |
| 5 | [Tests wait for events and webhooks](tickets/epic-async-outcomes/epic-async-outcomes.md) |
| 6 | [Tests reuse logins safely](tickets/epic-auth-session/epic-auth-session.md) |
| 7 | [Tests assert on downloaded files](tickets/epic-file-readers/epic-file-readers.md) |
| 8 | [Changed tests are burned in before merge](tickets/epic-burn-in/epic-burn-in.md) |
| 11 | [Other projects can depend on the library](tickets/epic-release/epic-release.md) |

New stories cover the aggregate PR gate (1.3), tagged Python package
infrastructure (11.3), and the docs site (11.4). Story 11.2 records the future
maintainer-approved 1.0.0 public release. The first distribution version is
0.1.0. The current verification status is recorded in each story.

See [shared contracts](contracts.md).
