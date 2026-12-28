"""Leveled console and file logging with per-test context."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import IntEnum
from pathlib import Path
from typing import TypeVar, overload

from filelock import FileLock
from pydantic_core import to_jsonable_python

T = TypeVar("T")


class LogLevel(IntEnum):
    DEBUG = 10
    INFO = 20
    STEP = 25
    SUCCESS = 30
    WARNING = 40
    ERROR = 50


@dataclass(frozen=True)
class LogOptions:
    level: LogLevel = LogLevel.DEBUG
    console: bool = True
    colorize: bool = True
    timestamps: bool = True
    worker_id: bool = True
    file: bool = False
    consolidated: bool = False
    output_dir: Path = Path("playwright-logs")


_CONTEXT: ContextVar[str | None] = ContextVar("playwright_utils_test", default=None)
_LOCK = threading.RLock()
_COLORS = {
    LogLevel.DEBUG: "90",
    LogLevel.INFO: "36",
    LogLevel.STEP: "35",
    LogLevel.SUCCESS: "32",
    LogLevel.WARNING: "33",
    LogLevel.ERROR: "31",
}


def _disabled(name: str) -> bool:
    return os.getenv(name, "").lower().strip() == "true"


def _log_path(options: LogOptions, now: datetime, test: str | None) -> Path:
    directory = Path(options.output_dir) / now.date().isoformat()
    if not test or options.consolidated:
        return directory / "test-logs.log"
    stem = re.sub(r"[^a-zA-Z0-9_.-]+", "_", test)[:110]
    digest = hashlib.sha256(test.encode()).hexdigest()[:12]
    return directory / f"{stem}-{digest}.log"


@contextmanager
def _test_context(node_id: str) -> Iterator[None]:
    token = _CONTEXT.set(node_id)
    try:
        path = _log_path(log.options, datetime.now(UTC), node_id)
        if (
            log.options.file
            and not log.options.consolidated
            and not (_disabled("SILENT") or _disabled("DISABLE_FILE_LOGS"))
        ):
            try:
                path.unlink(missing_ok=True)
            except OSError as error:
                print(f"Cannot reset log file: {error}", file=sys.stderr)
        yield
    finally:
        _CONTEXT.reset(token)


class Logger:
    """Write structured test messages using shared or per-message options."""

    def __init__(self, options: LogOptions = LogOptions()) -> None:
        self.options = options

    def configure(self, options: LogOptions = LogOptions()) -> None:
        self.options = options

    def write(self, level: LogLevel, value: object, options: LogOptions | None = None) -> None:
        options = options or self.options
        if level < options.level or _disabled("SILENT"):
            return
        try:
            value = value if isinstance(value, str) else json.dumps(to_jsonable_python(value))
        except Exception:
            try:
                value = str(value)
            except Exception:
                value = f"<{type(value).__name__}>"
        now = datetime.now(UTC)
        test = _CONTEXT.get()
        prefix = []
        if options.timestamps:
            prefix.append(now.isoformat(timespec="milliseconds"))
        if options.worker_id:
            prefix.append(f"[{os.getpid()}:{threading.get_ident()}]")
        prefix.append(level.name)
        if test and options.consolidated:
            prefix.append(f"[{test}]")
        line = " ".join(prefix) + ": " + str(value)
        with _LOCK:
            if options.console and not _disabled("DISABLE_CONSOLE_LOGS"):
                colored = options.colorize and sys.stdout.isatty()
                print(f"\033[{_COLORS[level]}m{line}\033[0m" if colored else line)
            if options.file and not _disabled("DISABLE_FILE_LOGS"):
                path = _log_path(options, now, test)
                try:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with (
                        FileLock(f"{path}.lock", timeout=1),
                        path.open("a", encoding="utf-8") as file,
                    ):
                        file.write(line + "\n")
                except (OSError, TimeoutError) as error:
                    print(f"Cannot write log file: {error}", file=sys.stderr)

    def debug(self, value: object, options: LogOptions | None = None) -> None:
        self.write(LogLevel.DEBUG, value, options)

    def info(self, value: object, options: LogOptions | None = None) -> None:
        self.write(LogLevel.INFO, value, options)

    def success(self, value: object, options: LogOptions | None = None) -> None:
        self.write(LogLevel.SUCCESS, value, options)

    def warning(self, value: object, options: LogOptions | None = None) -> None:
        self.write(LogLevel.WARNING, value, options)

    def error(self, value: object, options: LogOptions | None = None) -> None:
        self.write(LogLevel.ERROR, value, options)

    @overload
    def step(self, name: str, *, options: LogOptions | None = None) -> None: ...
    @overload
    def step(
        self, name: str, action: Callable[[], T], *, options: LogOptions | None = None
    ) -> T: ...

    def step(
        self, name: str, action: Callable[[], T] | None = None, *, options: LogOptions | None = None
    ) -> T | None:
        """Log a named step and optionally run an action, preserving its result or exception."""
        self.write(LogLevel.STEP, name, options)
        if action is None:
            return None
        started = time.monotonic()
        try:
            result = action()
        except BaseException:
            self.error(f"{name} failed ({time.monotonic() - started:.3f}s)", options)
            raise
        self.success(f"{name} finished ({time.monotonic() - started:.3f}s)", options)
        return result


log = Logger()
