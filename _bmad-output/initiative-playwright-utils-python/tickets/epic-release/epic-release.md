---
type: epic
title: "Other projects can depend on the library"
parent: initiative-playwright-utils-python
covers: ["CAP-11"]
companions: [_bmad-output/initiative-playwright-utils-python/contracts.md]
refined: true
---

# Epic 11. Other projects can depend on the library

Consumers can install the Python package and use the published documentation.

| Story | Outcome | Status |
| --- | --- | --- |
| [11.1](tickets/story-a-separate-project-uses-the-library-from-its-readme.md) | A separate project uses the library from its README | Implemented |
| [11.2](tickets/story-version-one-is-public.md) | Version one is public | Pending approved publication |
| [11.3](tickets/story-verified-python-distributions-can-be-released-from-a-tag.md) | Verified Python distributions can be released from a tag | Implemented locally. Hosted setup pending |
| [11.4](tickets/story-vitepress-documents-the-python-library.md) | VitePress documents the Python library | Implemented locally. Hosted setup pending |

## Requirements

- **E11-REQ-01 Local publish**. make build creates a wheel and source distribution locally, including package metadata.
- **E11-REQ-02 Lean dependencies**. The package declares JSON Schema, YAML, Excel, PDF and pytest as optional extras. CSV and ZIP use the standard library.
- **E11-REQ-03 Missing optional library**. IF a feature's optional library is absent, THEN that feature shall name the dependency to add.
- **E11-REQ-04 Consumer check**. CI checks separate isolated installs of the wheel and source distribution.
- **E11-REQ-05 Compiled examples**. The consumer compiles all Python examples and executes the exact README example.
- **E11-REQ-06 Migration table**. The docs map TypeScript and Java utilities to Python counterparts and document the API-only scope.
- **E11-REQ-07 Tagged release**. A maintainer-approved release tag publishes the verified distributions and PyPI Trusted Publishing attestations.
- **E11-REQ-08 Tested release**. IF any check fails on the tagged commit, THEN CI shall publish nothing.
- **E11-REQ-09 Release notes**. WHEN a version is published, the release workflow shall create notes from Conventional Commits.
- **E11-REQ-10 Version guard**. Require the release tag to match project.version. Manual runs verify without publishing.
- **E11-REQ-11 Trusted Publishing**. Upload the tested distributions and attestations via the PyPI environment.
- **E11-REQ-12 GitHub release**. Attach the same artifacts and produce notes from Conventional Commits.
- **E11-REQ-13 Docs content**. Cover every public feature with Python usage examples and options.
- **E11-REQ-14 Verified links and snippets**. Build the VitePress site and check the Python example syntax.
- **E11-REQ-15 Pages deployment**. Deploy the site from GitHub Actions with the repository's Pages base path.
