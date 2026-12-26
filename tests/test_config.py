import sqlite3
from contextlib import closing
import pytest
from argus_assistant.config import Config
from argus_assistant.storage import database

def test_theme(tmp_path):
    c = Config(tmp_path)
    assert c.theme() == "dark"
    c.set_theme("light")
    assert c.theme() == "light"
    with pytest.raises(ValueError):
        c.set_theme("invalid")

def test_migration(tmp_path):
    path = tmp_path / "db"
    with database(path) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 1
    with closing(sqlite3.connect(path)) as connection, connection as db:
        db.execute("PRAGMA user_version = 99")
    with pytest.raises(RuntimeError):
        with database(path):
            pass
