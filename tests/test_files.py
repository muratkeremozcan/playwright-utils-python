from io import BytesIO
from zipfile import ZipFile

import pytest
from openpyxl import Workbook
from pypdf import PdfWriter

from playwright_utils.files import (
    CsvOptions,
    CsvReadError,
    PdfOptions,
    XlsxOptions,
    ZipReadError,
    extract_zip,
    read_csv,
    read_csv_content,
    read_pdf,
    read_xlsx,
    read_zip,
)


def test_csv_header_disambiguation_encoding_and_width(tmp_path):
    path = tmp_path / "export.csv"
    path.write_bytes(" name ; name ;\n Düne ; 3 ;\n".encode("latin-1"))
    result = read_csv(path, CsvOptions(encoding="latin-1"))
    assert result.file.name == "export.csv"
    assert result.headers == ("name", "name_1", "Column3")
    assert result.rows == ({"name": "Düne", "name_1": "3", "Column3": None},)
    assert read_csv_content("a||b", CsvOptions(parse_headers=False)).rows == (
        {"1": "a", "2": None, "3": "b"},
    )
    with pytest.raises(CsvReadError, match="1 values for 2 headers"):
        read_csv_content("a,b\n1")


def test_xlsx_active_sheet_blank_cells_and_nonheader_mode():
    book = Workbook()
    book.active.title = "First"
    book.active.append(["name", "active"])
    book.active.append(["Dune", True])
    second = book.create_sheet("Details")
    second.append(["name", None, "name"])
    second.append(["Arrival", 7, '=CONCAT("saved"," later")'])
    second.append([None, None, None])
    second.append(["Contact", 3, "x", "ignored"])
    buffer = BytesIO()
    book.save(buffer)
    raw = buffer.getvalue()
    parsed = read_xlsx(raw, XlsxOptions(sheet_name="Details"))
    assert parsed.active_sheet.headers == ("name", "Column2", "name_1")
    assert parsed.active_sheet.rows == (
        {"name": "Arrival", "Column2": 7, "name_1": None},
        {"name": None, "Column2": None, "name_1": None},
        {"name": "Contact", "Column2": 3, "name_1": "x"},
    )
    assert read_xlsx(raw, XlsxOptions(parse_headers=False)).active_sheet.rows[1]["2"] is True
    assert read_xlsx(raw, XlsxOptions(sheet_name="Missing")).active_sheet.name == "First"


def test_pdf_metadata_page_limit_and_empty_text():
    writer = PdfWriter()
    writer.add_blank_page(width=300, height=400)
    writer.add_blank_page(width=300, height=400)
    writer.add_metadata({"/Title": "Export"})
    buffer = BytesIO()
    writer.write(buffer)
    result = read_pdf(buffer.getvalue(), PdfOptions(max_pages=1))
    assert result.page_count == 2
    assert result.vector_based
    assert result.text == ""
    assert result.extraction_notes
    assert result.metadata["Title"] == "Export"


def test_zip_extracts_csv_without_writing_to_disk(tmp_path):
    archive = tmp_path / "export.zip"
    with ZipFile(archive, "w") as file:
        file.writestr("folder/export.csv", "status\nready\n")
        file.writestr("folder/", "")
    assert read_zip(archive).entries == ("folder/export.csv", "folder/")
    assert read_csv(extract_zip(archive.read_bytes(), "folder/export.csv")).rows == (
        {"status": "ready"},
    )
    with pytest.raises(ZipReadError, match="no entry"):
        extract_zip(archive, "folder")
    assert list(tmp_path.iterdir()) == [archive]
