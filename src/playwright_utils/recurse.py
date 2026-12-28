"""Poll synchronous commands on the caller's thread."""

from __future__ import annotations

import math
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Generic, TypeVar

from .log import log

T = TypeVar("T")


@dataclass(frozen=True)
class RecurseAttempt(Generic[T]):
    value: T
    iteration: int
    elapsed: float
    timeout: float
    successful: bool


@dataclass(frozen=True)
class RecurseOptions(Generic[T]):
    timeout: float = 30
    interval: float = 1
    log: str | None = None
    log_attempts: bool = False
    error_message: str = "Polling timed out"
    on_attempt: Callable[[RecurseAttempt[T]], None] | None = None
    post: Callable[[RecurseAttempt[T]], None] | None = None

    def __post_init__(self) -> None:
        if not math.isfinite(self.timeout) or self.timeout < 0:
            raise ValueError("polling timeout must be finite and nonnegative")
        if not math.isfinite(self.interval) or self.interval <= 0:
            raise ValueError("polling interval must be finite and positive")


class RecurseError(RuntimeError):
    """Base error for polling failures."""


class RecurseTimeoutError(RecurseError):
    def __init__(self, message: str, attempt: RecurseAttempt[Any]) -> None:
        self.timeout = attempt.timeout
        self.iterations = attempt.iteration
        self.last_value = attempt.value
        super().__init__(f"{message} after {self.iterations} attempt(s) in {self.timeout:g}s")


class RecurseCommandError(RecurseError):
    def __init__(self, iteration: int) -> None:
        self.iteration = iteration
        super().__init__(f"Polling command failed on attempt {iteration}")


class RecursePredicateError(RecurseError):
    def __init__(self, iteration: int, value: object) -> None:
        self.iteration = iteration
        self.value = value
        super().__init__(f"Polling condition failed on attempt {iteration}")


def recurse(
    command: Callable[[], T],
    predicate: Callable[[T], bool],
    options: RecurseOptions[T] | None = None,
) -> T:
    """Return the first result accepted by the predicate. Times are in seconds."""
    options = options or RecurseOptions()
    log.debug(options.log or f"Polling for {options.timeout:g}s every {options.interval:g}s")
    start = time.monotonic()
    iteration = 0
    while True:
        iteration += 1
        try:
            value = command()
        except Exception as error:
            raise RecurseCommandError(iteration) from error
        last_assertion = None
        try:
            successful = bool(predicate(value))
        except AssertionError as error:
            last_assertion = error
            successful = False
        except Exception as error:
            raise RecursePredicateError(iteration, value) from error
        elapsed = time.monotonic() - start
        attempt = RecurseAttempt(value, iteration, elapsed, options.timeout, successful)
        if options.log_attempts:
            log.debug(f"Polling attempt {iteration}: accepted={successful}, elapsed={elapsed:.3f}s")
        if options.on_attempt:
            options.on_attempt(attempt)
        if successful:
            if options.log:
                log.success(options.log)
            if options.post:
                options.post(attempt)
            return value
        remaining = options.timeout - (time.monotonic() - start)
        if remaining <= 0:
            raise RecurseTimeoutError(options.error_message, attempt) from last_assertion
        time.sleep(min(options.interval, remaining))


def recurse_until_asserted(
    command: Callable[[], T],
    assertions: Callable[[T], None],
    options: RecurseOptions[T] | None = None,
) -> T:
    """Return the first result for which the assertions pass."""

    def check(value: T) -> bool:
        assertions(value)
        return True

    return recurse(command, check, options)
