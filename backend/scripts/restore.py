"""Restore an encrypted backup into an EMPTY database.

    set DATABASE_URL=...        (the empty database to fill)
    set BACKUP_KEY=...
    python scripts/restore.py ..\\backups\\ndc-tolon-YYYYMMDD-HHMMSS.dump.enc

It never drops anything. If the database already has tables, it stops.
"""

import subprocess
import sys
from pathlib import Path

from backup import connection, need
from cryptography.fernet import Fernet, InvalidToken


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Give the backup file to restore.")
    options, environment = connection(need("DATABASE_URL"))
    try:
        data = Fernet(need("BACKUP_KEY")).decrypt(Path(sys.argv[1]).read_bytes())
    except InvalidToken:
        sys.exit("Wrong BACKUP_KEY, or the file is damaged.")
    count = subprocess.run(
        ["psql", *options, "--tuples-only", "--no-align", "--command",
         "select count(*) from information_schema.tables where table_schema = 'public'"],
        env=environment,
        capture_output=True,
        text=True,
    )  # fmt: skip
    if count.returncode:
        sys.exit(count.stderr)
    if count.stdout.strip() != "0":
        sys.exit("That database is not empty. Create a new one and restore into it.")
    result = subprocess.run(
        ["pg_restore", "--no-owner", "--no-privileges", "--exit-on-error", "--single-transaction", *options],
        input=data,
        env=environment,
        capture_output=True,
    )
    if result.returncode:
        sys.exit(result.stderr.decode(errors="replace"))
    print("Restored. Check it by signing in and opening a few records.")


if __name__ == "__main__":
    main()
