import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path


def data_dir():
    root = Path(
        os.environ.get(
            "OBSIA_DATA_DIR",
            Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "obsia",
        )
    )
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    return root


class Database:
    def __init__(self, path=None):
        self.path = Path(path) if path else data_dir() / "obsia.sqlite3"
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.connect() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            migrations = Path(__file__).resolve().parents[2] / "migrations"
            for migration in sorted(migrations.glob("*.sql")):
                if int(migration.name.split("_")[0]) > version:
                    db.executescript(migration.read_text())
        self.path.chmod(0o600)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=WAL")
        try:
            with db:
                yield db
        finally:
            db.close()

    def backup(self):
        import secrets

        target = self.path.parent / f"backup-{secrets.token_hex(6)}.sqlite3"
        with self.connect() as source, sqlite3.connect(target) as destination:
            source.backup(destination)
        target.chmod(0o600)
        return target


def rows(db, sql, params=()):
    return [dict(row) for row in db.execute(sql, params)]


def setting(db, key, default=None):
    row = db.execute("SELECT value_json FROM app_settings WHERE key=?", (key,)).fetchone()
    return json.loads(row[0]) if row else default


def put_setting(db, key, value):
    db.execute(
        "INSERT INTO app_settings(key,value_json) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json,updated_at=CURRENT_TIMESTAMP",
        (key, json.dumps(value)),
    )
