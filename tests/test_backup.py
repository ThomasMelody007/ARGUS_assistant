import unittest,tempfile,zipfile,json,sqlite3
from pathlib import Path
from contextlib import closing
from argus_assistant.backup import create_backup
from argus_assistant.storage import set_setting

class BackupTests(unittest.TestCase):
    def test_database_backup_and_no_credential_or_log_export(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            set_setting(root/"settings.db","theme","dark")
            (root/"application.log").write_text("not included")
            target=root/"backup.zip"
            self.assertEqual(create_backup(root,target),1)
            with zipfile.ZipFile(target) as archive:
                self.assertEqual(set(archive.namelist()),{"manifest.json","settings.db"})
                self.assertFalse(json.loads(archive.read("manifest.json"))["credentials_included"])
                copy=root/"verified.db"
                copy.write_bytes(archive.read("settings.db"))
            with closing(sqlite3.connect(copy)) as db:
                self.assertEqual(db.execute("SELECT value FROM settings WHERE key='theme'").fetchone(),("dark",))
            with self.assertRaises(ValueError):create_backup(root,target)
