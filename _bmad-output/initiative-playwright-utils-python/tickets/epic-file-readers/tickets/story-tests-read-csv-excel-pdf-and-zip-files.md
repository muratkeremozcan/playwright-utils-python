---
id: 1
type: "story"
title: "Tests read CSV, Excel, PDF and ZIP files"
parent: "epic-file-readers"
covers: ["E07-REQ-01", "E07-REQ-02", "E07-REQ-03", "E07-REQ-04", "E07-REQ-05", "E07-REQ-06", "E07-REQ-07", "E07-REQ-08", "E07-REQ-09", "E07-REQ-10"]
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6"]
context: ["_bmad-output/initiative-playwright-utils-python/contracts.md"]
after: ["1.1"]
refined: true
hitl: false
risk: "low"
---

# 7.1 Tests read CSV, Excel, PDF and ZIP files

Tests read CSV, Excel, PDF and ZIP files.

## Acceptance criteria

- **E07-REQ-01 CSV rows**. The CSV reader shall return headers and one map per row.
- **E07-REQ-02 CSV sources**. CSV accepts a path or bytes through read_csv and accepts text through read_csv_content.
- **E07-REQ-03 CSV options**. The CSV reader shall honor delimiter, auto-detection, encoding, header and trim options.
- **E07-REQ-04 Excel sheets**. The Excel reader shall return every sheet with typed cell values.
- **E07-REQ-05 Active sheet**. IF the named sheet does not exist, THEN the Excel reader shall use the first sheet as active.
- **E07-REQ-06 PDF text**. The PDF reader shall return text, page count and metadata.
- **E07-REQ-07 Vector PDF**. IF a PDF has no extractable text, THEN the PDF reader shall flag it as vector-based without throwing.
- **E07-REQ-08 ZIP entries**. The ZIP reader shall list entry names and extract a requested entry to bytes.
- **E07-REQ-09 ZIP entry missing**. IF the requested entry is absent, THEN the ZIP reader shall throw an exception naming it.
- **E07-REQ-10 Unreadable file**. IF a file is missing or corrupt, THEN each reader shall throw a format-specific exception with the path.

## Verification

`tests/test_files.py` uses representative in-memory exports and files to verify values, metadata and ZIP entry extraction.

## Status

Implemented.
