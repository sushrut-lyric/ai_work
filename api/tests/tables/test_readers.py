# Tests for readers.py: what a file becomes, and why a file is refused. No database.
import io

import openpyxl
import pytest

from api import settings
from api.tables.readers import OLD_EXCEL, Rejected, read_file


def xlsx(rows: list[list[object]]) -> bytes:
    book = openpyxl.Workbook()
    sheet = book.active
    assert sheet is not None
    for row in rows:
        sheet.append(row)
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def test_a_csv_with_a_byte_order_mark_is_read() -> None:
    labels, rows = read_file("a.csv", "﻿Name,Qty\nbolt,3\nnut,\n".encode())
    assert labels == ["Name", "Qty"]
    assert rows == [["bolt", "3"], ["nut", None]]


def test_semicolon_and_tab_separated_files_are_read() -> None:
    assert read_file("a.csv", b"a;b\n1;2\n")[0] == ["a", "b"]
    assert read_file("a.csv", b"a\tb\n1\t2\n")[0] == ["a", "b"]


def test_windows_text_is_read() -> None:
    _, rows = read_file("a.csv", "city\nZürich\n".encode("cp1252"))
    assert rows == [["Zürich"]]


def test_blank_rows_are_dropped_and_blank_cells_are_none() -> None:
    _, rows = read_file("a.csv", b"a,b\n1,\n,\n  ,  \n2,x\n")
    assert rows == [["1", None], ["2", "x"]]


def test_a_short_row_is_padded() -> None:
    _, rows = read_file("a.csv", b"a,b,c\n1,2\n")
    assert rows == [["1", "2", None]]


def test_a_row_longer_than_the_header_names_the_row() -> None:
    with pytest.raises(Rejected, match="Row 3 has more values than the 2 column names"):
        read_file("a.csv", b"a,b\n1,2\n1,2,3\n")


def test_an_xlsx_first_sheet_is_read_with_whole_numbers_and_dates_as_text() -> None:
    from datetime import date, datetime

    data = xlsx(
        [
            ["Qty", "Price", "Day", "At", "Ok"],
            [3.0, 1.5, date(2026, 4, 1), datetime(2026, 4, 1, 9, 30), True],
        ]
    )
    labels, rows = read_file("a.xlsx", data)
    assert labels == ["Qty", "Price", "Day", "At", "Ok"]
    assert rows == [["3", "1.5", "2026-04-01", "2026-04-01 09:30:00", "true"]]


def test_the_old_excel_format_is_refused_with_its_reason() -> None:
    with pytest.raises(Rejected) as refused:
        read_file("Rates 2025.xls", b"\xd0\xcf\x11\xe0")
    assert refused.value.reason == OLD_EXCEL


def test_other_extensions_are_refused() -> None:
    with pytest.raises(Rejected, match="Only CSV and XLSX"):
        read_file("a.pdf", b"x")


def test_a_broken_xlsx_is_refused() -> None:
    with pytest.raises(Rejected, match="not a readable XLSX"):
        read_file("a.xlsx", b"not a zip")


@pytest.mark.parametrize(
    ("data", "reason"),
    [
        (b"", "empty"),
        (b"a,b\n", "no rows"),
        (b",,\n1,2,3\n", "no column names"),
        (b"a,b\n1,\x00\n", "cannot be stored"),
    ],
)
def test_empty_and_unusable_files_are_refused(data: bytes, reason: str) -> None:
    with pytest.raises(Rejected, match=reason):
        read_file("a.csv", data)


def test_a_file_over_the_size_limit_says_the_limit() -> None:
    with pytest.raises(Rejected, match="larger than 20 MB"):
        read_file("a.csv", b"x" * (settings.MAX_FILE_BYTES + 1))


def test_a_file_over_the_row_limit_says_the_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "MAX_ROWS", 3)
    with pytest.raises(Rejected, match="more than 3 rows"):
        read_file("a.csv", b"a\n1\n2\n3\n4\n")
