# Burn-in

Find pytest modules affected by Git changes and repeat them as a group. Run from
the project root in an environment with the library and pytest installed.

```sh
playwright-utils-burn-in --base main --list
playwright-utils-burn-in --base origin/main --repeat 5
playwright-utils-burn-in --base origin/main --shard 1/2
make burn-in BASE=origin/main REPEAT=3
```

## In a uv project

Add the [pytest extra](./installation.md#with-uv) to your development
dependencies. Run burn-in with the project's installed test dependencies.

```sh
uv run playwright-utils-burn-in --base origin/main --repeat 5
```

## With uvx

Run the published CLI in an isolated environment. Use `--from` to name the
distribution, and include the `pytest` extra for collection and execution.

```sh
uvx --from 'playwright-utils-python[pytest]' playwright-utils-burn-in --help
uvx --from 'playwright-utils-python[pytest]' playwright-utils-burn-in --base main --list
```

Run the second command from a Git checkout where `main` exists. Listing
affected tests imports them during pytest collection. This example works when
the tests' imports are available in the isolated environment. Use `uv run`
for tests that need the project's installed dependencies.

## Selection and reports

The analyzer includes commits since the branch diverged, staged and unstaged
changes, and untracked files outside Git's ignore rules. It follows Python
imports through source and test roots, links conftests to dependent tests, and
matches resource filenames used in string literals. Runtime-generated imports
and filenames require a full test run.

`config/burn-in.json` accepts `source_roots`, `test_roots`,
`resource_roots`, `skip_patterns`, `test_patterns`, `pytest_args`,
`percentage`, `repeat` and `base`. `--config` selects a different file.
Patterns are relative to the project and use `*`, `?`, and `**`.
Sampling prioritizes directly changed test modules before other affected
modules. The default test arguments exclude container tests.

Pytest collection counts eligible cases per module before sharding. Each shard
gets whole modules balanced by that count. Empty selections succeed. All
repetitions run even after a failure, and any failed repetition makes burn-in
fail. The `build/burn-in` directory contains `selection.txt`, `list.log`,
and one JUnit XML report per repetition.

`BurnInAnalyzer(BurnInOptions(...)).analyze()` exposes changed and skipped files,
selected and affected modules, and whether every source could be parsed. CI
fetches full Git history and compares the pull request against its base commit.
