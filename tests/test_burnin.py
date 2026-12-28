import json
import os
import subprocess
import sys
from pathlib import Path

from playwright_utils.burnin import BurnInAnalyzer, BurnInOptions


def git(root, *args):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    return subprocess.run(
        ["git", "-c", "core.hooksPath=/dev/null", *args],
        cwd=root,
        env=env,
        check=True,
        capture_output=True,
    )


def repo(root, files):
    git(root, "init", "-b", "main")
    git(root, "config", "user.name", "Burn-in test")
    git(root, "config", "user.email", "test@example.invalid")
    for file, content in files.items():
        path = root / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    git(root, "add", ".")
    git(root, "commit", "-m", "initial")
    git(root, "switch", "-c", "feature")


def test_transitive_changes_select_exact_tests(tmp_path):
    files = {
        "src/client/helpers.py": "VALUE = 1\n",
        "src/client/core.py": "from .helpers import VALUE\n",
        "tests/test_direct.py": "from client.helpers import VALUE\n\ndef test_direct():\n    assert VALUE\n",
        "tests/test_transitive.py": "from client.core import VALUE\n\ndef test_transitive():\n    assert VALUE\n",
        "tests/test_other.py": "def test_other():\n    assert True\n",
        "tests/test_extra.py": "def test_extra():\n    assert True\n",
        "tests/test_unique.py": "def test_unique():\n    assert True\n",
    }
    repo(tmp_path, files)
    (tmp_path / "src/client/helpers.py").write_text("VALUE = 2\n")
    (tmp_path / "README.md").write_text("# unrelated\n")
    scan = BurnInAnalyzer(BurnInOptions(project_root=tmp_path)).analyze()
    assert scan.tests == ("tests/test_direct.py", "tests/test_transitive.py")
    assert scan.skipped_files == ("README.md",)
    assert scan.dependencies_read
    git(tmp_path, "add", "src/client/helpers.py")
    git(tmp_path, "commit", "-m", "change a dependency")
    (tmp_path / "src/client/helpers.py").write_text(files["src/client/helpers.py"])
    assert BurnInAnalyzer(BurnInOptions(project_root=tmp_path)).analyze().tests == scan.tests


def test_resource_and_conftest_changes_and_deleted_source(tmp_path):
    repo(
        tmp_path,
        {
            "tests/conftest.py": "VALUE = 1\n",
            "tests/test_first.py": "import missing_later\nKEY = 'fixture.json'\n",
            "tests/test_second.py": "def test_any():\n    assert True\n",
            "src/missing_later.py": "VALUE = True\n",
            "tests/data/fixture.json": "{}",
        },
    )
    analyzer = BurnInAnalyzer(BurnInOptions(project_root=tmp_path))
    (tmp_path / "src/missing_later.py").unlink()
    (tmp_path / "tests/data/fixture.json").write_text('{"key": 3}')
    assert analyzer.analyze().tests == ("tests/test_first.py",)
    (tmp_path / "tests/conftest.py").write_text("VALUE = 2\n")
    assert analyzer.analyze().tests == ("tests/test_first.py", "tests/test_second.py")


def test_cli_repeats_through_failure_and_produces_reports(tmp_path):
    repo(
        tmp_path,
        {
            "tests/test_stable.py": "def test_stable():\n    assert True\n",
            "tests/test_flaky.py": "def test_flaky():\n    assert True\n",
        },
    )
    script = """
from pathlib import Path

def test_flaky():
    counter = Path("counter")
    value = int(counter.read_text()) + 1 if counter.exists() else 1
    counter.write_text(str(value))
    assert value != 2
"""
    (tmp_path / "tests/test_flaky.py").write_text(script)
    (tmp_path / "tests/test_stable.py").write_text("def test_stable():\n    assert 2 + 2 == 4\n")
    config = tmp_path / "burn-in.json"
    config.write_text(json.dumps({"pytest_args": ["-q"]}))
    args = [
        sys.executable,
        "-m",
        "playwright_utils.burnin",
        "--config",
        str(config),
        "--repeat",
        "3",
    ]
    env = {key: value for key, value in os.environ.items() if key != "PYTEST_ADDOPTS"}
    run = subprocess.run(args, cwd=tmp_path, env=env, text=True, capture_output=True, check=False)
    assert run.returncode == 1, run.stdout + run.stderr
    assert (tmp_path / "counter").read_text() == "3"
    report_dir = tmp_path / "build/burn-in"
    assert len(list(report_dir.glob("repetition-*.xml"))) == 3
    assert "3 repetition(s), 1 failed" in run.stdout
    first = subprocess.run(
        [*args, "--list", "--shard", "1/2"], cwd=tmp_path, env=env, capture_output=True, check=True
    )
    second = subprocess.run(
        [*args, "--list", "--shard", "2/2"], cwd=tmp_path, env=env, capture_output=True, check=True
    )
    selections = {
        line
        for reply in (first, second)
        for line in reply.stdout.decode().splitlines()
        if line.startswith("tests/")
    }
    assert selections == {"tests/test_flaky.py", "tests/test_stable.py"}
    assert Path(report_dir / "selection.txt").read_text() in {f"{path}\n" for path in selections}
