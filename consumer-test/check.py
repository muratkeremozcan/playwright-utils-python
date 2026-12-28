"""Build confidence in what a separate project receives from the distributions."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tomllib
from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryDirectory
from textwrap import dedent

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONSUMER_MARKER = "<!-- consumer-check -->"
FENCE_OPEN = re.compile(r"^[ \t]*(`{3,}|~{3,})(.*)$")


def markdown_sources() -> Iterator[Path]:
    """Include site pages and the README. Skip dependencies and generated pages."""
    yield PROJECT_ROOT / "README.md"
    for source, directories, files in os.walk(PROJECT_ROOT / "docs"):
        directories[:] = sorted(
            name for name in directories if not name.startswith(".") and name != "node_modules"
        )
        yield from (Path(source) / name for name in sorted(files) if name.endswith(".md"))


def python_examples(path: Path) -> Iterator[tuple[str, int, bool]]:
    """Read complete Python fenced blocks with their source line and optional marker."""
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    start = 0
    while start < len(lines):
        opening = FENCE_OPEN.match(lines[start].rstrip("\n"))
        if not opening:
            start += 1
            continue
        fence, info = opening.groups()
        closing = re.compile(rf"^[ \t]*{re.escape(fence)}{fence[0]}*[ \t]*$")
        end = start + 1
        while end < len(lines) and not closing.fullmatch(lines[end].rstrip("\n")):
            end += 1
        language = re.match(r"[\w+-]+", info.strip())
        if language and language.group() in {"python", "py"}:
            if end == len(lines):
                raise ValueError(f"{path}:{start + 1}: Python fence is unclosed")
            marked = start > 0 and lines[start - 1].strip() == CONSUMER_MARKER
            yield dedent("".join(lines[start + 1 : end])), start + 2, marked
        start = end + 1


def readme_example() -> str:
    """Syntax-check every example and return the README example that runs against HTTP."""
    readme_snippets = []
    count = 0
    for path in markdown_sources():
        for code, lineno, marked in python_examples(path):
            compile("\n" * (lineno - 1) + code, str(path.relative_to(PROJECT_ROOT)), "exec")
            count += 1
            if marked and path == PROJECT_ROOT / "README.md":
                readme_snippets.append(code)
    if len(readme_snippets) != 1:
        raise ValueError(f"Expected one {CONSUMER_MARKER} Python block in README.md")
    print(f"Compiled {count} Python documentation examples", flush=True)
    return readme_snippets[0]


def only_artifact(directory: Path, pattern: str) -> Path:
    matching = sorted(directory.glob(pattern))
    if len(matching) != 1:
        raise ValueError(f"Expected one {pattern} in {directory}. Found {len(matching)}")
    return matching[0].resolve()


def run(command: list[str], cwd: Path) -> None:
    subprocess.run(command, cwd=cwd, check=True)


def verify_installation(
    artifact: Path, project_name: str, version: str, example: str, *, install_extras: bool
) -> None:
    print(f"Checking {artifact.name} in a clean consumer environment", flush=True)
    with TemporaryDirectory(prefix="playwright-utils-consumer-") as directory:
        consumer = Path(directory)
        virtualenv = consumer / ".venv"
        python = virtualenv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        run(["uv", "venv", "--python", sys.executable, str(virtualenv)], consumer)
        install = ["uv", "pip", "install", "--python", str(python)]
        run([*install, str(artifact)], consumer)
        smoke_test = consumer / "smoke.py"
        shutil.copyfile(Path(__file__).with_name("smoke.py"), smoke_test)
        example_path = consumer / "readme_example.py"
        example_path.write_text(example, encoding="utf-8")
        smoke = [str(python), "-I", str(smoke_test), project_name, version, str(example_path)]
        run(smoke, consumer)
        if install_extras:
            run([*install, f"{project_name}[files,pytest,schema] @ {artifact.as_uri()}"], consumer)
            run([*smoke, "--extras"], consumer)
        run(["uv", "pip", "check", "--python", str(python)], consumer)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path, help="Directory containing one wheel and one sdist")
    parser.add_argument("--version", help="Expected version, defaulting to pyproject.toml")
    args = parser.parse_args()
    project = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))[
        "project"
    ]
    version = args.version or project["version"]
    example = readme_example()
    distribution_name = re.sub(r"[-_.]+", "_", project["name"]).lower()
    wheel = only_artifact(args.dist, f"{distribution_name}-{version}-*.whl")
    sdist = only_artifact(args.dist, f"{distribution_name}-{version}.tar.gz")
    verify_installation(wheel, project["name"], version, example, install_extras=True)
    verify_installation(sdist, project["name"], version, example, install_extras=False)


if __name__ == "__main__":
    main()
