# Tests for ingest.py. The naming rules need no database; loading runs in Postgres and rolls back.
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import psycopg
import pytest
from psycopg import sql

from api import db
from api.tables import ingest, profile
from api.tables.readers import read_file

OCEAN = Path(__file__).parents[4] / "evals" / "datasets" / "ocean"


def test_names_are_lower_snake_case() -> None:
    assert ingest.sql_names(["Port of Loading", "Leg cost (GBP)", " Asset-ID "]) == [
        "port_of_loading",
        "leg_cost_gbp",
        "asset_id",
    ]


def test_blank_labels_are_named_by_position() -> None:
    assert ingest.sql_names(["a", "b", "", "d", "", "!!"]) == [
        "a",
        "b",
        "col_3",
        "d",
        "col_5",
        "col_6",
    ]


def test_repeated_names_get_a_number() -> None:
    assert ingest.sql_names(["Rate", "rate", "RATE", "rate_2"]) == [
        "rate",
        "rate_2",
        "rate_3",
        "rate_2_2",
    ]


def test_a_name_never_starts_with_a_digit_and_accents_go() -> None:
    assert ingest.sql_names(["2026Q2", "Café"]) == ["col_2026q2", "cafe"]


def test_a_very_long_label_is_cut() -> None:
    assert len(ingest.sql_names(["x" * 200])[0]) <= ingest.NAME_LIMIT


@pytest.fixture
def scratch(database: None) -> Iterator[psycopg.Connection[Any]]:
    """A connection whose changes are all rolled back at the end of the test."""
    with db.connection() as conn, conn.transaction(force_rollback=True):
        yield conn


def load(conn: psycopg.Connection[Any], csv: str) -> tuple[list[str], list[str]]:
    labels, rows = read_file("t.csv", csv.encode())
    names = ingest.sql_names(labels)
    return names, ingest.load(conn, "raw", "zz_t", names, rows)


def test_types_are_found_by_postgres(scratch: psycopg.Connection[Any]) -> None:
    _, types = load(
        scratch,
        "n,d,day,flag,word\n1,1.5,2026-04-01,true,a\n2,2,2026-04-02,FALSE,b\n,,,,\n3,2.25,2026-04-03,true,\n",
    )
    assert types == ["integer", "decimal", "date", "boolean", "text"]


def test_values_that_do_not_fit_one_type_stay_text(scratch: psycopg.Connection[Any]) -> None:
    _, types = load(
        scratch,
        "mixed,dates,ids,bad_date\n1,2026-04-01,007,2026-13-45\nx,01/04/2026,008,2026-04-01\n",
    )
    assert types == ["text", "text", "text", "text"]


def test_an_empty_column_is_text_and_empty_cells_are_null(scratch: psycopg.Connection[Any]) -> None:
    load(scratch, "a,b\n1,\n2,\n")
    row = scratch.execute("select count(*), count(b) from raw.zz_t").fetchone()
    assert row == (2, 0)


def test_sixty_columns_all_load(scratch: psycopg.Connection[Any]) -> None:
    header = ",".join(f"c{i}" for i in range(60))
    values = ",".join(str(i) for i in range(60))
    names, types = load(scratch, f"{header}\n{values}\n")
    assert len(names) == 60 and set(types) == {"integer"}


def test_the_profile_counts_what_is_in_the_table(scratch: psycopg.Connection[Any]) -> None:
    names, types = load(scratch, "carrier,cost\nA,10\nA,20\nB,\nA,5\n")
    columns = [{"name": n, "type": t} for n, t in zip(names, types, strict=True)]
    result = profile.profile(scratch, sql.Identifier("raw", "zz_t"), columns)
    carrier, cost = result
    assert carrier["rows"] == 4 and carrier["distinct"] == 2 and carrier["nulls"] == 0
    assert carrier["top"] == [["A", 3], ["B", 1]]
    assert (cost["nulls"], cost["min"], cost["max"]) == (1, "5", "20")


def test_the_most_common_values_of_every_column_come_back_in_order(
    scratch: psycopg.Connection[Any],
) -> None:
    rows = "".join(f"{c},{n % 7}\n" for n, c in enumerate("ccbbbaaddeefg"))
    names, types = load(scratch, "letter,num\n" + rows)
    columns = [{"name": n, "type": t} for n, t in zip(names, types, strict=True)]
    letter, num = profile.profile(scratch, sql.Identifier("raw", "zz_t"), columns)
    assert letter["top"] == [["b", 3], ["a", 2], ["c", 2], ["d", 2], ["e", 2]]
    assert num["top"] == [["0", 2], ["1", 2], ["2", 2], ["3", 2], ["4", 2]]


@pytest.mark.skipif(not OCEAN.is_dir(), reason="the sample data sits beside the repo, not in it")
@pytest.mark.parametrize(
    ("file", "rows"),
    [
        ("Sailing schedule.xlsx", 312),
        ("Ocean freight rates.csv", 1184),
        ("Container options.csv", 1347),
        ("Factory leg costs.csv", 54),
    ],
)
def test_the_sample_files_load_with_their_row_counts(
    scratch: psycopg.Connection[Any], file: str, rows: int
) -> None:
    labels, found = read_file(file, (OCEAN / file).read_bytes())
    ingest.load(scratch, "raw", "zz_sample", ingest.sql_names(labels), found)
    counted = scratch.execute("select count(*) from raw.zz_sample").fetchone()
    assert counted == (rows,)
