"""Secure Hidden Password Prompt for MongoDB Atlas (.env updater).

Lets the user enter their MongoDB Atlas database password privately in the terminal
using Python's `getpass.getpass()` (characters are hidden and never printed or logged).
Automatically URL-encodes special characters (e.g., @, #, :, /, %) for valid MongoDB SRV URIs
and restricts `.env` permissions to owner read/write only (`chmod 600`).

Usage:
    source .venv/bin/activate
    python -m src.utils.configure_mongodb_password
"""

from __future__ import annotations

import getpass
import os
import re
from pathlib import Path
from urllib.parse import quote_plus

from src.utils.config import PROJECT_ROOT

DEFAULT_CLUSTER_PARAMS = "compressors=zlib"


def main() -> None:
    env_path: Path = PROJECT_ROOT / ".env"
    if not env_path.exists():
        raise FileNotFoundError(
            f"Missing {env_path}. Restore it from .env.example first."
        )

    print("=" * 72)
    print("MongoDB Atlas Private Password Configuration (Hidden Terminal Prompt)")
    print("=" * 72)
    cluster_user = os.getenv("MONGODB_ATLAS_USER", "").strip() or input(
        "Enter MongoDB Atlas DB username (e.g. my_db_user): "
    ).strip()
    cluster_host = os.getenv("MONGODB_ATLAS_HOST", "").strip() or input(
        "Enter MongoDB Atlas cluster host (e.g. mycluster.xxxxx.mongodb.net): "
    ).strip()
    if not cluster_user or not cluster_host:
        raise SystemExit("Cancelled: both Atlas username and cluster host are required.")

    print(f"Cluster  : {cluster_host}")
    print(f"Username : {cluster_user}")
    print("Note     : Password characters will NOT appear while you type. Nothing is logged.")
    print("-" * 72)

    pw1 = getpass.getpass("Enter MongoDB Atlas database password: ").strip()
    if not pw1:
        raise SystemExit("Cancelled: password cannot be empty.")

    pw2 = getpass.getpass("Re-enter password to confirm         : ").strip()
    if pw1 != pw2:
        raise SystemExit("Cancelled: passwords did not match. Please re-run.")

    encoded_pw = quote_plus(pw1)
    new_uri = f"mongodb+srv://{cluster_user}:{encoded_pw}@{cluster_host}/?{DEFAULT_CLUSTER_PARAMS}"

    content = env_path.read_text(encoding="utf-8")
    if re.search(r"^MONGODB_URI=.*$", content, flags=re.MULTILINE):
        updated = re.sub(
            r"^MONGODB_URI=.*$",
            lambda _: f"MONGODB_URI={new_uri}",
            content,
            count=1,
            flags=re.MULTILINE,
        )
    else:
        updated = content.rstrip() + f"\nMONGODB_URI={new_uri}\n"

    env_path.write_text(updated, encoding="utf-8")
    os.chmod(env_path, 0o600)

    print("-" * 72)
    print("SUCCESS: MONGODB_URI saved privately in .env (permissions set to 600).")
    print("STORAGE_MODE remains 'local'. Your password was NOT printed or logged.")
    print("=" * 72)


if __name__ == "__main__":
    main()
