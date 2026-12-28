from itertools import count

import pytest

from playwright_utils.log import Logger, LogLevel, LogOptions, log
from playwright_utils.recurse import (
    RecurseCommandError,
    RecurseOptions,
    RecursePredicateError,
    RecurseTimeoutError,
    recurse,
    recurse_until_asserted,
)


def test_polling_retries_and_reports_attempts():
    counter = count(1)
    attempts = []
    successes = []
    assert (
        recurse(
            lambda: next(counter),
            lambda result: result == 3,
            RecurseOptions(
                timeout=1, interval=0.001, on_attempt=attempts.append, post=successes.append
            ),
        )
        == 3
    )
    assert [attempt.successful for attempt in attempts] == [False, False, True]
    assert successes == [attempts[-1]]


def test_polling_assertions_cause_and_falsy_success():
    def require_two(value):
        assert value == 2, "expected two"

    with pytest.raises(RecurseTimeoutError) as failure:
        recurse_until_asserted(lambda: 0, require_two, RecurseOptions(timeout=0))
    assert failure.value.iterations == 1
    assert failure.value.last_value == 0
    assert "expected two" in str(failure.value.__cause__)
    assert recurse(lambda: None, lambda value: value is None) is None


def test_polling_stops_on_command_or_predicate_failure():
    def crash():
        raise ValueError("terminal")

    with pytest.raises(RecurseCommandError) as failure:
        recurse(crash, bool)
    assert failure.value.iteration == 1
    with pytest.raises(RecursePredicateError) as failure:
        recurse(lambda: 7, lambda _: crash())
    assert failure.value.value == 7


def test_log_steps_file_output_and_levels(tmp_path, capsys):
    logger = Logger(
        LogOptions(
            level=LogLevel.INFO, output_dir=tmp_path, file=True, timestamps=False, worker_id=False
        )
    )
    logger.debug("hidden")
    assert logger.step("outer", lambda: logger.step("inner", lambda: 42)) == 42
    with pytest.raises(KeyError):
        logger.step("failure", lambda: {}["missing"])
    lines = capsys.readouterr().out.splitlines()
    assert lines[:2] == ["STEP: outer", "STEP: inner"]
    assert lines[-1].startswith("ERROR: failure failed")
    assert next(tmp_path.rglob("*.log")).read_text().splitlines() == lines


def test_pytest_assigns_test_logs(pytester):
    pytester.makeconftest("""
from pathlib import Path
from playwright_utils.log import LogOptions, log

log.configure(LogOptions(file=True, console=False, output_dir=Path("logs")))
""")
    pytester.makepyfile("""
import pytest
from playwright_utils.log import log

@pytest.fixture
def lifecycle():
    log.info("setup")
    yield
    log.info("teardown")

@pytest.mark.parametrize("value", [1, 2])
def test_logged(lifecycle, value):
    log.step(f"example {value}")
""")
    result = pytester.runpytest_subprocess()
    result.assert_outcomes(passed=2)
    logs = list((pytester.path / "logs").rglob("*.log"))
    assert len(logs) == 2
    assert all("setup" in path.read_text() and "teardown" in path.read_text() for path in logs)
    assert sorted("example 1" in path.read_text() for path in logs) == [False, True]


def test_configured_log_silence(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("SILENT", "true")
    log.info("quiet", LogOptions(file=True, output_dir=tmp_path))
    assert not list(tmp_path.iterdir())
    assert not capsys.readouterr().out
