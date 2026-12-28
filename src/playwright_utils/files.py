"""Read CSV, XLSX, PDF and ZIP exports from paths or bytes."""

from __future__ import annotations

import csv
import io
import zipfile
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypeAlias

Source: TypeAlias = str | Path | bytes


@dataclass(frozen=True)
class FileInfo:
    path: str
    name: str
    extension: str


class FileReadError(ValueError):
    format = "export"

    def __init__(self, path: str, reason: str) -> None:
        self.path = path
        super().__init__(f"Cannot read {self.format} file {path}: {reason}")


class CsvReadError(FileReadError):
    format = "CSV"


class XlsxReadError(FileReadError):
    format = "XLSX"


class PdfReadError(FileReadError):
    format = "PDF"


class ZipReadError(FileReadError):
    format = "ZIP"


@dataclass(frozen=True)
class CsvOptions:
    delimiter: str | None = None
    encoding: str = "utf-8-sig"
    parse_headers: bool = True
    trim: bool = True


@dataclass(frozen=True)
class CsvFile:
    file: FileInfo
    headers: tuple[str, ...]
    rows: tuple[dict[str, str | None], ...]


@dataclass(frozen=True)
class XlsxOptions:
    sheet_name: str | None = None
    parse_headers: bool = True


@dataclass(frozen=True)
class XlsxSheet:
    name: str
    headers: tuple[str, ...]
    rows: tuple[dict[str, Any], ...]


@dataclass(frozen=True)
class XlsxFile:
    file: FileInfo
    sheets: dict[str, XlsxSheet]
    active_sheet: XlsxSheet


@dataclass(frozen=True)
class PdfOptions:
    max_pages: int | None = None
    merge_pages: bool = True

    def __post_init__(self) -> None:
        if self.max_pages is not None and self.max_pages < 1:
            raise ValueError("max_pages must be positive")


@dataclass(frozen=True)
class PdfFile:
    file: FileInfo
    text: str
    page_count: int
    metadata: dict[str, str]
    vector_based: bool
    extraction_notes: str | None


@dataclass(frozen=True)
class ZipArchive:
    file: FileInfo
    entries: tuple[str, ...]


def _file(source: Source, extension: str) -> FileInfo:
    if isinstance(source, bytes):
        return FileInfo("<bytes>", "<bytes>", extension)
    path = Path(source)
    return FileInfo(str(source), path.name, path.suffix.removeprefix(".").lower())


def _bytes(source: Source) -> bytes:
    return source if isinstance(source, bytes) else Path(source).read_bytes()


@contextmanager
def _reading(error_type: type[FileReadError], info: FileInfo) -> Iterator[None]:
    try:
        yield
    except FileReadError:
        raise
    except FileNotFoundError as error:
        raise error_type(info.path, "the file does not exist") from error
    except Exception as error:
        raise error_type(info.path, str(error)) from error


def _headers(values: Sequence[Any], *, trim: bool = True) -> tuple[str, ...]:
    names: list[str] = []
    used: set[str] = set()
    for index, value in enumerate(values, 1):
        base = "" if value is None else str(value)
        if trim:
            base = base.strip()
        base = base or f"Column{index}"
        name = base
        suffix = 1
        while name in used:
            name = f"{base}_{suffix}"
            suffix += 1
        used.add(name)
        names.append(name)
    return tuple(names)


def _csv(text: str, info: FileInfo, options: CsvOptions) -> CsvFile:
    delimiter = options.delimiter
    if delimiter is None:
        try:
            delimiter = csv.Sniffer().sniff(text[:8192], delimiters=",;\t|").delimiter
        except csv.Error:
            # The first populated row still identifies the delimiter in a ragged file.
            first_line = next((line for line in text.splitlines() if line.strip()), "")
            try:
                delimiter = csv.Sniffer().sniff(first_line, delimiters=",;\t|").delimiter
            except csv.Error:
                delimiter = ","
    records = (
        [value.strip() if options.trim else value for value in row]
        for row in csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
        if row and (len(row) > 1 or row[0])
    )
    first = next(records, None)
    if first is None:
        return CsvFile(info, (), ())
    headers = _headers(first, trim=options.trim) if options.parse_headers else ()
    rows = [] if options.parse_headers else [_csv_row(first, ())]
    for values in records:
        if headers and len(values) != len(headers):
            raise CsvReadError(
                info.path,
                f"row {len(rows) + 1} has {len(values)} values for {len(headers)} headers",
            )
        rows.append(_csv_row(values, headers))
    return CsvFile(info, headers, tuple(rows))


def _csv_row(values: Sequence[str], headers: tuple[str, ...]) -> dict[str, str | None]:
    return {
        key: value or None
        for key, value in zip(
            headers or tuple(map(str, range(1, len(values) + 1))), values, strict=True
        )
    }


def read_csv(source: Source, options: CsvOptions = CsvOptions()) -> CsvFile:
    """Read delimited fields from a path or bytes."""
    info = _file(source, "csv")
    with _reading(CsvReadError, info):
        return _csv(_bytes(source).decode(options.encoding), info, options)


def read_csv_content(text: str, options: CsvOptions = CsvOptions()) -> CsvFile:
    """Read CSV text already held in memory."""
    info = FileInfo("<content>", "<content>", "csv")
    with _reading(CsvReadError, info):
        return _csv(text.removeprefix("\ufeff"), info, options)


def read_xlsx(source: Source, options: XlsxOptions = XlsxOptions()) -> XlsxFile:
    """Read worksheets and saved formula values."""
    info = _file(source, "xlsx")
    with _reading(XlsxReadError, info):
        try:
            from openpyxl import load_workbook
        except ImportError as error:
            raise XlsxReadError(info.path, "install playwright-utils-python[files]") from error
        book = load_workbook(
            io.BytesIO(_bytes(source)), read_only=True, data_only=True, keep_links=False
        )
        try:
            sheets = {}
            for sheet in book.worksheets:
                cells = sheet.iter_rows(values_only=True)
                if options.parse_headers:
                    first = next(cells, ())
                    width = max(
                        (i for i, value in enumerate(first, 1) if value is not None), default=0
                    )
                    headers = _headers(first[:width])
                    rows = tuple(dict(zip(headers, row[:width], strict=True)) for row in cells)
                else:
                    headers = ()
                    rows = tuple({str(i): value for i, value in enumerate(row, 1)} for row in cells)
                sheets[sheet.title] = XlsxSheet(sheet.title, headers, rows)
            chosen = (
                options.sheet_name if options.sheet_name in sheets else next(iter(sheets), None)
            )
            if chosen is None:
                raise XlsxReadError(info.path, "the workbook has no worksheets")
            return XlsxFile(info, sheets, sheets[chosen])
        finally:
            book.close()


def read_pdf(source: Source, options: PdfOptions = PdfOptions()) -> PdfFile:
    """Extract page text and document metadata."""
    info = _file(source, "pdf")
    with _reading(PdfReadError, info):
        try:
            from pypdf import PdfReader
        except ImportError as error:
            raise PdfReadError(info.path, "install playwright-utils-python[files]") from error
        reader = PdfReader(io.BytesIO(_bytes(source)))
        page_count = len(reader.pages)
        if not page_count:
            raise PdfReadError(info.path, "the file has no pages")
        text = "\n".join(page.extract_text() or "" for page in reader.pages[: options.max_pages])
        text = " ".join(text.split()) if options.merge_pages else text.strip()
        metadata = {
            key.removeprefix("/"): value
            for key, value in (reader.metadata or {}).items()
            if isinstance(value, str)
        }
        return PdfFile(
            info,
            text,
            page_count,
            metadata,
            not text,
            "No extractable text was found. The pages may hold images or vector shapes."
            if not text
            else None,
        )


def read_zip(source: Source) -> ZipArchive:
    """List entries without writing or extracting any files."""
    info = _file(source, "zip")
    with _reading(ZipReadError, info), zipfile.ZipFile(io.BytesIO(_bytes(source))) as archive:
        return ZipArchive(info, tuple(archive.namelist()))


def extract_zip(source: Source, entry: str) -> bytes:
    """Read one exact entry into memory and check its CRC."""
    info = _file(source, "zip")
    with _reading(ZipReadError, info), zipfile.ZipFile(io.BytesIO(_bytes(source))) as archive:
        try:
            return archive.read(entry)
        except KeyError as error:
            raise ZipReadError(info.path, f"it has no entry named {entry!r}") from error
