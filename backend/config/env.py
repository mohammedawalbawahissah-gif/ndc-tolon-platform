"""Environment variable helpers shared by the settings modules."""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent

# utf-8-sig tolerates the byte-order mark some Windows editors add.
load_dotenv(BACKEND_DIR / ".env", encoding="utf-8-sig")


def required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ImproperlyConfigured(f"Missing environment variable {name}. See backend/.env.example.")
    return value


def csv(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]
