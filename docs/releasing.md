# Releasing

## Repository setup

1. Push the repository to its GitHub remote. Set GitHub Pages to use **GitHub Actions**.
2. Add the pending publisher for `playwright-utils-python` on PyPI. Use the
   GitHub owner and repository, workflow `release.yml`, and environment `pypi`.
   Configure tag deployment rules and reviewers for the GitHub environment as
   required by the maintainer.
3. After the first pull request reports the `gate` status, require it on the
   default branch. The gate aggregates the pull-request workflows, including
   the quality checks, distribution consumer, docs, and burn-in.

## Verify and publish

Run `make check` and `make test-docker`. The manual **Release** workflow
builds and verifies the package as a dry run. On a release commit, set
`project.version` in `pyproject.toml`, refresh `uv.lock`, and push the matching
tag, for example `v0.1.0` for version `0.1.0`.

The tagged workflow verifies the version, tests the library and real webhook
providers, builds docs, and installs the wheel and sdist separately. PyPI
Trusted Publishing uploads the verified artifacts and their attestations.
GitHub Release attaches the same distributions and generates notes from
Conventional Commits. Verify the published version with an isolated install.

```sh
uv run --isolated --no-project --with 'playwright-utils-python==0.1.0' python -c 'from playwright_utils.api import ApiRequest'
```
