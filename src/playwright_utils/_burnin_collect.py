"""Send pytest collection data back to the burn-in parent process."""

import json
import os
from collections import Counter
from pathlib import Path

import pytest


def pytest_collection_finish(session: pytest.Session) -> None:
    report = os.environ.get("PLAYWRIGHT_UTILS_BURNIN_COLLECTION")
    if report:
        counts = Counter(str(item.path.resolve()) for item in session.items)
        Path(report).write_text(json.dumps(counts), encoding="utf-8")
