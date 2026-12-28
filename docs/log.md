# Logging

Use `log` in library code, helpers, and tests. The logger supports debug, info,
step, success, warning, and error levels.

```python
from pathlib import Path

from playwright_utils.log import LogLevel, LogOptions, log

log.configure(LogOptions(level=LogLevel.INFO, file=True, output_dir=Path("playwright-logs")))
log.info({"task": "create movie", "title": "Dune"})
movie = log.step("Create a movie", lambda: create_movie("Dune"))
```

A step with a callable returns the callable's value. A failed step logs its
name and elapsed time before reraising the original exception.

Console entries include UTC time and process and thread IDs by default. The
`console`, `colorize`, `timestamps` and `worker_id` options control that
output. `file=True` writes plain text under the output directory and UTC date.
With pytest, the test's node ID determines the filename, including parametrized
invocations. Set `consolidated=True` to append all entries to `test-logs.log`.
Entries outside a test also go to the shared file.

`SILENT=true`, `DISABLE_CONSOLE_LOGS=true` and `DISABLE_FILE_LOGS=true`
override output options. Request and auth utilities share this logger. Keep
credentials out of log messages.
