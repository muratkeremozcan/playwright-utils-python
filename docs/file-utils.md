# File readers

Read an export from a path or bytes. Use `response.raw_body` for an API
download. Every result includes the source path, filename and extension.

```python
from playwright_utils.files import extract_zip, read_csv, read_csv_content, read_xlsx

report = read_csv(extract_zip("exports.zip", "reports/summary.csv"))
assert report.rows[0]["status"] == "ready"

table = read_csv_content("name,age\nAda,37")
assert table.rows[0]["age"] == "37"

book = read_xlsx("report.xlsx")
assert book.active_sheet.headers
```

| Format | Functions | Options |
| --- | --- | --- |
| CSV | `read_csv`, `read_csv_content` | Delimiter, encoding, header parsing, trimming |
| XLSX | `read_xlsx` | Active sheet name, header parsing |
| PDF | `read_pdf` | Maximum pages to extract, merge page text |
| ZIP | `read_zip`, `extract_zip` | List entries or read one named entry into bytes |

CSV detects comma, semicolon, tab, and pipe. Values remain strings. Empty cells
are `None`. Blank and duplicate headers get unique names. Use
`parse_headers=False` to address cells with 1-based string keys.

XLSX exposes every worksheet and a selected active sheet. It uses the first sheet
when the requested name is absent. Dates and times have
no implicit timezone. Formulas use cached values saved by the workbook author.
PDF exposes extracted text, total page count, and metadata. Pages with images
or shapes can have no extractable text. In that case `vector_based` is true
and `extraction_notes` explains the result.

Install `playwright-utils-python[files]` for XLSX and PDF. Reader failures raise
format-specific subclasses of `FileReadError` with the path and reason. ZIP
extraction reads one entry into memory and writes no files.
