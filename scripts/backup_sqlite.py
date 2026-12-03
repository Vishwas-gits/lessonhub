import argparse
import os
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Sequence

from backend.config import settings


def create_database_backup(source: Path, destination: Path) -> Path:
    source = source.expanduser().resolve()
    destination = destination.expanduser().resolve()
    if source == destination:
        raise ValueError("Backup destination must differ from the live database.")
    if not source.is_file():
        raise FileNotFoundError(f"Database file does not exist: {source}")
    if destination.exists():
        raise FileExistsError(f"Backup already exists: {destination}")

    destination.parent.mkdir(parents=True, exist_ok=True)
    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.name}.",
        suffix=".tmp",
        dir=destination.parent,
    )
    os.close(file_descriptor)
    temporary = Path(temporary_name)
    source_connection = None
    backup_connection = None
    try:
        source_connection = sqlite3.connect(source, timeout=30)
        backup_connection = sqlite3.connect(temporary, timeout=30)
        source_connection.backup(backup_connection)
        integrity = backup_connection.execute("PRAGMA integrity_check").fetchone()
        if not integrity or integrity[0] != "ok":
            raise sqlite3.DatabaseError("SQLite backup failed its integrity check.")
        backup_connection.close()
        backup_connection = None
        os.replace(temporary, destination)
    finally:
        if backup_connection is not None:
            backup_connection.close()
        if source_connection is not None:
            source_connection.close()
        temporary.unlink(missing_ok=True)

    return destination


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Create and verify a live SQLite database backup.")
    parser.add_argument(
        "--output",
        type=Path,
        help="Backup file path (defaults to a timestamped file in <database directory>/backups).",
    )
    args = parser.parse_args(argv)

    source = Path(settings.SQLITE_DB_PATH)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination = args.output or (
        source.parent / "backups" / f"lessonfoundry-{timestamp}.sqlite3"
    )
    try:
        backup_path = create_database_backup(source, destination)
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.error(str(error))
    print(f"Verified SQLite backup created at {backup_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
