"""Take an encrypted backup of the database.

    set DATABASE_URL=...        (the database to copy)
    set BACKUP_KEY=...          (from scripts/new_keys.py; keep it somewhere safe)
    python scripts/backup.py

Needs pg_dump (installed with PostgreSQL), the same major version as the server or newer.
Uploaded files are not included: see docs/backups.md.
"""

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlsplit

from cryptography.fernet import Fernet

FOLDER = Path(__file__).resolve().parent.parent.parent / "backups"


def connection(url: str) -> tuple[list[str], dict[str, str]]:
    """Command-line options for a database URL. The password goes in the environment only."""
    parts = urlsplit(url)
    if parts.scheme not in ("postgres", "postgresql") or not parts.path.strip("/"):
        sys.exit("DATABASE_URL must look like postgres://user:password@host:5432/name")
    options = [
        "--host", parts.hostname or "localhost",
        "--port", str(parts.port or 5432),
        "--username", unquote(parts.username or "postgres"),
        "--dbname", parts.path.lstrip("/"),
    ]  # fmt: skip
    return options, {**os.environ, "PGPASSWORD": unquote(parts.password or "")}


def need(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        sys.exit(f"Set {name} first.")
    return value


def main() -> None:
    options, environment = connection(need("DATABASE_URL"))
    fernet = Fernet(need("BACKUP_KEY"))
    result = subprocess.run(
        ["pg_dump", "--format=custom", "--no-owner", "--no-privileges", *options],
        env=environment,
        capture_output=True,
    )
    if result.returncode:
        sys.exit(result.stderr.decode(errors="replace"))
    FOLDER.mkdir(exist_ok=True)
    target = FOLDER / f"ndc-tolon-{datetime.now():%Y%m%d-%H%M%S}.dump.enc"
    target.write_bytes(fernet.encrypt(result.stdout))
    print(f"Backup written: {target} ({target.stat().st_size} bytes)")
    print("Copy it somewhere safe that is not this computer.")


if __name__ == "__main__":
    main()
