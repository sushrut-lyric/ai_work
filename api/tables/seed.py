# `make seed`: loads every CSV and XLSX in a folder as tables and says what happened to each.
import sys
from pathlib import Path

from api import db
from api.tables import intake

LOADABLE = (".csv", ".xlsx", ".xls")


def main(folder: Path) -> int:
    files = [(p.name, p.read_bytes()) for p in sorted(folder.iterdir()) if p.suffix in LOADABLE]
    db.open_pool()
    db.migrate()
    try:
        with db.connection() as conn:
            results = intake.add_files(conn, files)
    finally:
        db.close_pool()
    for result in results:
        if result.table:
            print(f"loaded    {result.table.file}: {result.table.rows:,} rows")
        else:
            print(f"rejected  {result.file}: {result.reason}")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
