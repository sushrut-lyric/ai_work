# The shapes the tables API sends, as the page reads them (web/src/types.ts mirrors this file).
from pydantic import BaseModel, Field


class Column(BaseModel):
    name: str
    label: str
    type: str


class Table(BaseModel):
    id: str
    table: str  # the SQL name, in raw
    name: str  # what the builder sees, from the file name
    file: str
    rows: int
    columns: list[Column]
    hash: str
    # The schema that holds its rows: never sent to the page, so empty when read back from one
    home: str = Field(default="", exclude=True)


class UploadResult(BaseModel):
    ok: bool
    table: Table | None = None
    file: str | None = None
    reason: str | None = None
    replaced: bool = False  # a table of the same name was there, and these rows replace it


class RowColumn(BaseModel):
    name: str
    type: str


class Rows(BaseModel):
    total: int
    columns: list[RowColumn]
    rows: list[list[str | None]]
