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

    def test_verify_recover_encrypted_records_without_exported_key(self):
        from argus_assistant.backup import verify_backup
        from argus_assistant.memory import MemoryStore,MemoryUnavailable
        class Vault:
            def __init__(self):self.keys={}
            def get(self,key):return self.keys.get(key)
            def store(self,key,value):self.keys[key]=value
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            vault=Vault()
            store=MemoryStore(root/"memory.db",vault)
            store.save("Private title","Private content")
            target=root/"backup.zip"
            create_backup(root,target)
            self.assertEqual(verify_backup(target),1)
            restore=root/"restored.db"
            with zipfile.ZipFile(target) as archive:
                restore.write_bytes(archive.read("memory.db"))
            self.assertNotIn(b"Private content",restore.read_bytes())
            self.assertEqual(MemoryStore(restore,vault).list()[0]["content"],"Private content")
            with self.assertRaises(MemoryUnavailable):MemoryStore(restore,Vault()).list()
            bad=root/"malicious.zip"
            with zipfile.ZipFile(bad,"w") as archive:
                archive.writestr("../escape.txt","bad")
            with self.assertRaises(ValueError):verify_backup(bad)
