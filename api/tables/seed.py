# `make seed`: loads every CSV and XLSX in a folder as a note's tables (n1 unless one is named)
# and says what happened to each.
import sys
from pathlib import Path

from api import db
from api.tables import intake

LOADABLE = (".csv", ".xlsx", ".xls")


def main(folder: Path, note_id: str) -> int:
    files = [(p.name, p.read_bytes()) for p in sorted(folder.iterdir()) if p.suffix in LOADABLE]
    db.open_pool()
    db.migrate()
    try:
        with db.connection() as conn:
            results = intake.add_files(conn, note_id, files)
    finally:
        db.close_pool()
    for result in results:
        if result.table:
            print(f"loaded    {result.table.file}: {result.table.rows:,} rows")
        else:
            print(f"rejected  {result.file}: {result.reason}")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "n1"))
