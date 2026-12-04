# Reads one uploaded file into a header and rows of text, or says why it cannot.
import csv
import io
import zipfile
from datetime import date, datetime
from typing import Any

import openpyxl
from openpyxl.utils.exceptions import InvalidFileException

from api import settings

Rows = list[list[str | None]]
MB = 1024 * 1024
OLD_EXCEL = "Old Excel format. Only CSV and XLSX are read. Save it as XLSX and upload it again."


class Rejected(Exception):
    """A file that cannot be loaded. The reason is written for the builder."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def read_file(name: str, data: bytes) -> tuple[list[str], Rows]:
    """Returns the header labels and the data rows, every cell as text or None."""
    if len(data) > settings.MAX_FILE_BYTES:
        limit = settings.MAX_FILE_BYTES // MB
        raise Rejected(f"The file is larger than {limit} MB, the limit for one file.")
    extension = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if extension == "csv":
        header, body = _csv(data)
    elif extension == "xlsx":
        header, body = _xlsx(data)
    elif extension == "xls":
        raise Rejected(OLD_EXCEL)
    else:
        raise Rejected("Only CSV and XLSX files are read.")
    return _shape(header, body)


def _csv(data: bytes) -> tuple[list[Any], list[list[Any]]]:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        # Excel saves CSV in the Windows code page unless told otherwise.
        try:
            text = data.decode("cp1252")
        except UnicodeDecodeError as error:
            raise Rejected(
                "The text is not UTF-8 and not Windows text. Save it as UTF-8."
            ) from error
    first_line = text.split("\n", 1)[0]
    delimiter = max(",;\t", key=first_line.count)
    try:
        table = list(csv.reader(io.StringIO(text, newline=""), delimiter=delimiter))
    except csv.Error as error:
        raise Rejected(f"The CSV cannot be read: {error}.") from error
    if not table:
        raise Rejected("The file is empty.")
    return table[0], table[1:]


def _xlsx(data: bytes) -> tuple[list[Any], list[list[Any]]]:
    try:
        book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        rows = [list(row) for row in book.worksheets[0].iter_rows(values_only=True)]
    except (zipfile.BadZipFile, InvalidFileException, KeyError, IndexError, ValueError) as error:
        raise Rejected(
            "This is not a readable XLSX file. Open it in Excel and save it again."
        ) from error
    if not rows:
        raise Rejected("The first sheet is empty.")
    return rows[0], rows[1:]


def _shape(header: list[Any], body: list[list[Any]]) -> tuple[list[str], Rows]:
    """Trims blank trailing header columns, drops blank rows, turns every cell into text."""
    labels = [_text(cell) or "" for cell in header]
    while labels and not labels[-1].strip():
        labels.pop()
    if not labels:
        raise Rejected("The first row has no column names.")
    rows: Rows = []
    for number, raw in enumerate(body, start=2):  # row 1 is the header
        cells = [_text(cell) for cell in raw]
        if any(cells[len(labels) :]):
            raise Rejected(
                f"Row {number} has more values than the {len(labels)} column names in row 1."
            )
        row = (cells + [None] * len(labels))[: len(labels)]
        if "\x00" in "".join(c for c in row if c):
            raise Rejected(f"Row {number} contains a character that cannot be stored.")
        if any(row):
            rows.append(row)
        if len(rows) > settings.MAX_ROWS:
            raise Rejected(f"The file has more than {settings.MAX_ROWS:,} rows, the limit.")
    if not rows:
        raise Rejected("The file has column names and no rows.")
    return labels, rows


def _text(cell: Any) -> str | None:
    if cell is None:
        return None
    if isinstance(cell, bool):
        return "true" if cell else "false"
    if isinstance(cell, datetime):
        midnight = cell.time().isoformat() == "00:00:00"
        return cell.date().isoformat() if midnight else cell.isoformat(sep=" ")
    if isinstance(cell, date):
        return cell.isoformat()
    if isinstance(cell, float) and cell.is_integer():
        return str(int(cell))
    value = str(cell)
    return value if value.strip() else None
