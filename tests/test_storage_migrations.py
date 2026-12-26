import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from argus_assistant.storage import database, get_setting, set_setting

class MigrationTests(unittest.TestCase):
    def test_existing_settings_retained(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'old.sqlite'
            with closing(sqlite3.connect(path)) as connection, connection as db:
                db.execute('CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
                db.execute('INSERT INTO settings VALUES (?,?)', ('theme','light'))
            self.assertEqual(get_setting(path, 'theme'), 'light')
            with database(path) as db:
                self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], 1)

    def test_failed_transaction_rolls_back(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'db.sqlite'
            set_setting(path, 'theme', 'dark')
            with self.assertRaises(RuntimeError):
                with database(path) as db:
                    db.execute('UPDATE settings SET value=?', ('light',))
                    raise RuntimeError('abort')
            self.assertEqual(get_setting(path, 'theme'), 'dark')
