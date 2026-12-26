import sqlite3
from pathlib import Path
from contextlib import contextmanager

SCHEMA_VERSION = 1

@contextmanager
def database(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version > SCHEMA_VERSION:
                raise RuntimeError("Database requires a newer application")
            if version < 1:
                connection.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
                connection.execute("PRAGMA user_version = 1")
            yield connection
    finally:
        connection.close()

def set_setting(path, key, value):
    with database(path) as db:
        db.execute('INSERT INTO settings VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (key, value))

def get_setting(path, key, default=None):
    with database(path) as db:
        row = db.execute('SELECT value FROM settings WHERE key=?', (key,)).fetchone()
        return row[0] if row else default
