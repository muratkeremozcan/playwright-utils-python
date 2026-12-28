# Burn-in

Find pytest modules affected by Git changes and repeat them as a group. Run from
the project root in an environment with the library and pytest installed.

```sh
playwright-utils-burn-in --base main --list
playwright-utils-burn-in --base origin/main --repeat 5
playwright-utils-burn-in --base origin/main --shard 1/2
make burn-in BASE=origin/main REPEAT=3
```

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
