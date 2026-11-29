"""Print fresh production secrets. Run: python scripts/new_keys.py

Store them in the hosting dashboard and in the constituency's password manager.
Nothing is written to disk.
"""

import secrets

from cryptography.fernet import Fernet

if __name__ == "__main__":
    print(f"DJANGO_SECRET_KEY={secrets.token_urlsafe(50)}")
    print(f"FIELD_ENCRYPTION_KEY={Fernet.generate_key().decode()}")
    print(f"BLIND_INDEX_KEY={secrets.token_urlsafe(48)}")
    print(f"BACKUP_KEY={Fernet.generate_key().decode()}   # for scripts/backup.py, not for the server")
