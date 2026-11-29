"""Create backend/.env for local development. Run: python scripts/init_env.py"""

import secrets
import sys
from getpass import getpass
from pathlib import Path
from urllib.parse import quote

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def main() -> None:
    if ENV_FILE.exists():
        sys.exit(f"{ENV_FILE} already exists. Delete it first if you want a new one.")
    password = getpass("PostgreSQL password for user 'postgres' (typing stays hidden): ")
    ENV_FILE.write_text(
        f"DJANGO_SECRET_KEY={secrets.token_urlsafe(50)}\n"
        f"DATABASE_URL=postgres://postgres:{quote(password, safe='')}@localhost:5432/ndc_tolon\n"
        "DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1\n"
        "DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost:3000\n",
        encoding="utf-8",
    )
    print(f"Created {ENV_FILE}")


if __name__ == "__main__":
    main()
