import argparse
import sqlite3
from pathlib import Path
from typing import Optional, Sequence

from scripts.backup_sqlite import create_database_backup


def create_restore_candidate(backup: Path, destination: Path) -> Path:
    return create_database_backup(backup, destination)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Create an integrity-checked restore candidate without replacing the live database."
    )
    parser.add_argument("--input", type=Path, required=True, help="Verified SQLite backup file.")
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="New candidate database path; existing files are never overwritten.",
    )
    args = parser.parse_args(argv)

    try:
        candidate = create_restore_candidate(args.input, args.output)
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.error(str(error))
    print(f"Verified restore candidate created at {candidate}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
