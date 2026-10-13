"""Configure the explicitly requested limited launch without logging credentials."""
import os
import secrets
import shutil
import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url


def prepare(app_dir: Path) -> None:
    app_dir = app_dir.resolve(strict=True)
    env_path = app_dir / ".env"
    original = env_path.read_text()
    values = dotenv_values(env_path)
    database = values.get("DATABASE_URL") or f"sqlite:///{app_dir.as_posix()}/backend/data/printeze_shop.db"
    url = make_url(database)
    sqlite_path = None
    if url.get_backend_name() == "sqlite":
        if not url.database or url.database == ":memory:":
            raise RuntimeError("Persistent database required")
        sqlite_path = Path(url.database)
        if not sqlite_path.is_absolute():
            sqlite_path = app_dir / "backend" / sqlite_path
        sqlite_path = sqlite_path.resolve(strict=True)
        database = f"sqlite:///{sqlite_path.as_posix()}"
    secret = values.get("SECRET_KEY") or ""
    replace_key = len(secret) < 40 or secret.startswith("local-")
    engine = create_engine(database)
    try:
        if replace_key:
            with engine.connect() as connection:
                tables = set(inspect(connection).get_table_names())
                for table in ("staff_profiles", "staff_invitations", "email_deliveries"):
                    if table in tables and connection.execute(text(f'SELECT 1 FROM "{table}" LIMIT 1')).first():
                        print("Existing encrypted records require key migration before replacing SECRET_KEY.", file=sys.stderr)
                        raise RuntimeError("Key migration required")
            secret = secrets.token_urlsafe(48)
    finally:
        engine.dispose()

    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    backup_dir = app_dir / ".deployment-backups" / stamp
    backup_dir.mkdir(parents=True, mode=0o700)
    shutil.copy2(env_path, backup_dir / ".env")
    os.chmod(backup_dir / ".env", 0o600)
    if sqlite_path is not None:
        with sqlite3.connect(f"{sqlite_path.as_uri()}?mode=ro", uri=True) as source:
            with sqlite3.connect(backup_dir / "database.sqlite3") as backup:
                source.backup(backup)
        os.chmod(backup_dir / "database.sqlite3", 0o600)

    updates = {
        "APP_ENV": "production", "LIMITED_LAUNCH": "true",
        "SECRET_KEY": secret, "FRONTEND_ORIGIN": "https://printezy.shop",
        "DATABASE_URL": database, "STORAGE_BACKEND": "local",
        "LOCAL_UPLOAD_DIR": str(app_dir / "backend" / "local_uploads"),
    }
    lines = []
    for line in original.splitlines():
        name = line.strip().removeprefix("export ").split("=", 1)[0].strip()
        if name not in updates:
            lines.append(line)
    for name, value in updates.items():
        if any(char in value for char in ("'", "\n", "\r")):
            raise RuntimeError("Unsupported environment value format")
        lines.append(f"{name}='{value}'")
    temporary = app_dir / f".env-limited-{stamp}"
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w") as output:
        output.write("\n".join(lines) + "\n")
    os.replace(temporary, env_path)
    print("Limited launch configured; environment and SQLite database backed up. Secret values were not logged.")


if __name__ == "__main__":
    try:
        prepare(Path(sys.argv[1]))
    except Exception:
        print("Limited-launch setup stopped; inspect server configuration privately. No credentials were logged.", file=sys.stderr)
        raise SystemExit(1) from None
