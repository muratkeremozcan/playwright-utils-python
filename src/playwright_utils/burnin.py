"""Find tests affected by Git changes and repeat them using pytest."""

from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
from collections import defaultdict, deque
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, fields, replace
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from typing import Any

from .log import log

_DEFAULT_REPORTS = Path("build/burn-in")


class BurnInError(RuntimeError):
    """Git, pytest or the burn-in config could not be used."""


def _pattern(pattern: str) -> re.Pattern[str]:
    if any(character in pattern for character in "[]{}!"):
        raise ValueError(f"Unsupported path pattern: {pattern!r}")
    parts = re.split(r"(\*\*/|\*\*|\*|\?)", pattern)
    wildcards = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}
    return re.compile("".join(wildcards.get(part, re.escape(part)) for part in parts))


@dataclass(frozen=True)
class BurnInOptions:
    project_root: Path = Path(".")
    base: str = "main"
    source_roots: tuple[str, ...] = ("src", ".")
    test_roots: tuple[str, ...] = ("tests",)
    resource_roots: tuple[str, ...] = ("src", "tests")
    skip_patterns: tuple[str, ...] = ("**/*.md", "docs/**", "config/**")
    test_patterns: tuple[str, ...] = ("**/test_*.py", "**/*_test.py")
    pytest_args: tuple[str, ...] = ("-m", "not docker")
    percentage: int = 100
    repeat: int = 3

    def __post_init__(self) -> None:
        if type(self.repeat) is not int or self.repeat < 1:
            raise ValueError("repeat must be a positive integer")
        if type(self.percentage) is not int or not 1 <= self.percentage <= 100:
            raise ValueError("percentage must be an integer between 1 and 100")
        if not isinstance(self.base, str) or not self.base.strip():
            raise ValueError("base must name a Git revision")
        for key in (
            "source_roots",
            "test_roots",
            "resource_roots",
            "skip_patterns",
            "test_patterns",
            "pytest_args",
        ):
            value = getattr(self, key)
            if not isinstance(value, (tuple, list)) or any(
                not isinstance(item, str) for item in value
            ):
                raise ValueError(f"{key} must be a sequence of strings")
            object.__setattr__(self, key, tuple(value))
        for pattern in (*self.skip_patterns, *self.test_patterns):
            _pattern(pattern)
        for name in (*self.source_roots, *self.test_roots, *self.resource_roots):
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError("Burn-in roots must be relative to the project")


@dataclass(frozen=True)
class BurnInSelection:
    tests: tuple[str, ...]
    affected_tests: tuple[str, ...]
    changed_files: tuple[str, ...]
    skipped_files: tuple[str, ...]
    dependencies_read: bool = True


def _git_path(value: str) -> str:
    return value.replace(os.sep, "/")


def _git(root: Path, *args: str) -> str:
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    try:
        cmd = subprocess.run(
            ["git", *args], cwd=root, env=env, text=True, capture_output=True, check=False
        )
    except OSError as error:
        raise BurnInError(f"Could not run Git in {root}: {error}") from error
    if cmd.returncode:
        raise BurnInError(
            f"Git {' '.join(args)} failed: {cmd.stderr.strip() or cmd.stdout.strip()}"
        )
    return cmd.stdout


def _paths(output: str) -> set[str]:
    return {_git_path(value) for value in output.split("\0") if value}


def _inside(path: str, root: str) -> bool:
    directory = PurePosixPath(root).as_posix()
    return directory == "." or path.startswith(directory.rstrip("/") + "/")


def _names(path: str, roots: Iterable[str]) -> set[str]:
    result = set()
    for root in roots:
        if _inside(path, root):
            relative = PurePosixPath(path).relative_to(root).with_suffix("")
            parts = relative.parts
            if parts[-1:] == ("__init__",):
                parts = parts[:-1]
            if parts:
                result.add(".".join(parts))
    return result


def _parents(module: str) -> set[str]:
    parts = module.split(".")
    return {".".join(parts[:i]) for i in range(1, len(parts) + 1)}


def _imports(tree: ast.AST, module_names: set[str], *, package_file: bool) -> set[str]:
    depends_on: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                depends_on.update(_parents(alias.name))
        elif isinstance(node, ast.ImportFrom):
            bases = {node.module or ""}
            if node.level:
                bases = set()
                for module in module_names:
                    package = module if package_file else module.rpartition(".")[0]
                    try:
                        name = importlib.util.resolve_name(
                            "." * node.level + (node.module or ""), package
                        )
                    except ImportError:
                        continue
                    bases.add(name)
            for base in bases:
                depends_on.update(_parents(base))
                depends_on.update(f"{base}.{alias.name}" for alias in node.names)
    return depends_on


def _related_files(
    root: Path, all_files: set[str], known_sources: set[str], options: BurnInOptions
) -> tuple[dict[str, set[str]], bool]:
    sources = {
        path
        for path in known_sources
        if path.endswith(".py")
        and any(_inside(path, folder) for folder in (*options.source_roots, *options.test_roots))
    }
    module_files: dict[str, set[str]] = defaultdict(set)
    modules_by_file = {}
    for path in sources:
        names = _names(path, (*options.source_roots, *options.test_roots))
        modules_by_file[path] = names
        for name in names:
            module_files[name].add(path)
    resources_by_name: dict[str, set[str]] = defaultdict(set)
    for path in known_sources - sources:
        if any(_inside(path, folder) for folder in options.resource_roots):
            resources_by_name[PurePosixPath(path).name].add(path)
    conftests = {path for path in sources if PurePosixPath(path).name == "conftest.py"}
    dependents: dict[str, set[str]] = defaultdict(set)
    complete = True
    for path in sorted(sources & all_files):
        try:
            tree = ast.parse((root / path).read_bytes(), filename=path)
        except (OSError, SyntaxError, UnicodeError) as error:
            log.warning(f"Cannot analyze imports in {path}: {type(error).__name__}")
            complete = False
            continue
        names = _imports(
            tree, modules_by_file[path], package_file=PurePosixPath(path).name == "__init__.py"
        )
        for name in names:
            for dependency in module_files.get(name, ()):
                dependents[dependency].add(path)
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                for resource in resources_by_name.get(PurePosixPath(node.value).name, ()):
                    dependents[resource].add(path)
        for conftest in conftests:
            if conftest != path and _inside(path, PurePosixPath(conftest).parent.as_posix()):
                dependents[conftest].add(path)
    return dependents, complete


class BurnInAnalyzer:
    """Find affected test modules using static imports and resource references."""

    def __init__(self, options: BurnInOptions = BurnInOptions()) -> None:
        self.options = options

    def analyze(self) -> BurnInSelection:
        options = self.options
        root = Path(options.project_root).resolve()
        base_sha = _git(
            root, "rev-parse", "--verify", "--end-of-options", f"{options.base}^{{commit}}"
        ).strip()
        merge_base = _git(root, "merge-base", "HEAD", base_sha).strip()
        changed = _paths(
            _git(
                root,
                "diff",
                "--relative",
                "--no-renames",
                "--name-only",
                "-z",
                merge_base,
                "HEAD",
                "--",
                ".",
            )
        )
        changed |= _paths(
            _git(
                root,
                "diff",
                "--cached",
                "--relative",
                "--no-renames",
                "--name-only",
                "-z",
                merge_base,
                "--",
                ".",
            )
        )
        changed |= _paths(
            _git(root, "diff", "--relative", "--no-renames", "--name-only", "-z", "--", ".")
        )
        untracked = _paths(
            _git(root, "ls-files", "--others", "--exclude-standard", "-z", "--", ".")
        )
        changed |= untracked
        files = _paths(_git(root, "ls-files", "--cached", "-z", "--", ".")) | untracked
        files = {file for file in files if (root / file).is_file()}
        skip = tuple(map(_pattern, options.skip_patterns))
        tests = tuple(map(_pattern, options.test_patterns))
        skipped = {file for file in changed if any(pattern.fullmatch(file) for pattern in skip)}
        relevant = changed - skipped
        dependents, complete = (
            _related_files(root, files, files | changed, options) if relevant else ({}, True)
        )
        affected = set(relevant)
        pending = deque(sorted(relevant)) if complete else deque()
        while pending:
            file = pending.popleft()
            for dependent in set(dependents.get(file, ())) - affected:
                affected.add(dependent)
                pending.append(dependent)
        test_files = sorted(
            (
                file
                for file in affected & files
                if any(_inside(file, folder) for folder in options.test_roots)
                and any(pattern.fullmatch(file) for pattern in tests)
                and not any(pattern.fullmatch(file) for pattern in skip)
            ),
            key=lambda file: (file not in relevant, file),
        )
        sample_size = math.ceil(len(test_files) * options.percentage / 100)
        return BurnInSelection(
            tuple(test_files[:sample_size]),
            tuple(test_files),
            tuple(sorted(changed)),
            tuple(sorted(skipped)),
            complete,
        )


def _shard(value: str) -> tuple[int, int]:
    if not re.fullmatch(r"[1-9]\d*/[1-9]\d*", value):
        raise argparse.ArgumentTypeError("shard must be in i/n form with 1 <= i <= n")
    index, count = map(int, value.split("/"))
    if index > count:
        raise argparse.ArgumentTypeError("shard must be in i/n form with 1 <= i <= n")
    return index, count


def _partition(counts: dict[str, int], shard: tuple[int, int]) -> list[str]:
    index, count = shard
    buckets: list[list[str]] = [[] for _ in range(min(count, len(counts)))]
    weights = [0] * len(buckets)
    for path, weight in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        bucket = min(range(len(buckets)), key=weights.__getitem__)
        buckets[bucket].append(path)
        weights[bucket] += weight
    return sorted(buckets[index - 1]) if index <= len(buckets) else []


def _load_options(root: Path, path: Path, *, explicit: bool) -> BurnInOptions:
    if not explicit and not path.exists():
        return BurnInOptions(project_root=root)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        allowed = {field.name for field in fields(BurnInOptions)} - {"project_root"}
        if not isinstance(data, dict) or set(data) - allowed:
            raise ValueError("expected a JSON object with known burn-in options")
        return BurnInOptions(project_root=root, **data)
    except (OSError, TypeError, ValueError) as error:
        raise BurnInError(f"Invalid burn-in config at {path}: {error}") from error


def _run(options: BurnInOptions, shard: tuple[int, int], list_only: bool) -> int:
    root = options.project_root
    selection = BurnInAnalyzer(options).analyze()
    reports = root / _DEFAULT_REPORTS
    reports.mkdir(parents=True, exist_ok=True)
    for file in reports.glob("repetition-*.xml"):
        file.unlink()
    for name in ("selection.txt", "list.log"):
        (reports / name).write_text("", encoding="utf-8")
    if not selection.tests:
        print("Burn-in found no affected tests")
        return 0
    command = [sys.executable, "-m", "pytest", *options.pytest_args]
    with TemporaryDirectory(prefix="burn-in-") as temporary:
        report = Path(temporary) / "collection.json"
        env = os.environ | {"PLAYWRIGHT_UTILS_BURNIN_COLLECTION": str(report)}
        result = subprocess.run(
            [
                *command,
                "-p",
                "playwright_utils._burnin_collect",
                "--collect-only",
                "--",
                *selection.tests,
            ],
            cwd=root,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
        (reports / "list.log").write_text(result.stdout, encoding="utf-8")
        if result.returncode not in (0, 5) or not report.exists():
            raise BurnInError(f"Pytest collection failed:\n{result.stdout}")
        raw: dict[str, Any] = json.loads(report.read_text(encoding="utf-8"))
    counts = {Path(path).relative_to(root).as_posix(): count for path, count in raw.items()}
    unused = set(selection.tests) - counts.keys()
    if unused:
        log.warning(f"No tests collected from: {', '.join(sorted(unused))}")
    chosen = _partition(counts, shard)
    (reports / "selection.txt").write_text(
        "".join(f"{path}\n" for path in chosen), encoding="utf-8"
    )
    if not chosen:
        print("Burn-in selected no runnable tests")
        return 0
    print("\n".join(chosen), flush=True)
    if list_only:
        return 0
    failures = 0
    executed = 0
    for iteration in range(1, options.repeat + 1):
        junit = reports / f"repetition-{iteration}.xml"
        status = subprocess.run(
            [*command, f"--junitxml={junit}", "--", *chosen], cwd=root, check=False
        ).returncode
        failures += status not in (0, 5)
        executed += status != 5
    print(f"Burn-in ran {executed} repetition(s), {failures} failed")
    return int(bool(failures))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="base Git branch, tag or commit")
    parser.add_argument("--repeat", type=int, help="number of pytest repetitions")
    parser.add_argument("--shard", type=_shard, default=(1, 1), metavar="i/n")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--list", action="store_true", help="collect and list without running")
    args = parser.parse_args(argv)
    root = Path.cwd().resolve()
    try:
        if args.repeat is not None and args.repeat < 1:
            raise ValueError("repeat must be a positive integer")
        options = _load_options(
            root, args.config or root / "config/burn-in.json", explicit=args.config is not None
        )
        changes = {
            name: value
            for name, value in {"base": args.base, "repeat": args.repeat}.items()
            if value is not None
        }
        return _run(replace(options, **changes), args.shard, args.list)
    except (BurnInError, OSError, ValueError) as error:
        print(f"Burn-in: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
