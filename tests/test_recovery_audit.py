from pathlib import Path
import tempfile,unittest
from argus_assistant.memory import MemoryStore
from argus_assistant.backup import create_backup
from argus_assistant.recovery_audit import audit_recovery


class Vault:
    def __init__(self):self.keys={}
    def get(self,name):return self.keys.get(name)
    def store(self,name,value):self.keys[name]=value


class TestRecoveryAudit(unittest.TestCase):
    def test_existing_key_missing_key_and_wrong_key(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            vault=Vault()
            MemoryStore(root/"memory.db",vault).save("private fixture","private value")
            archive=root/"backup.zip"
            create_backup(root,archive)
            with self.assertRaises(PermissionError):audit_recovery(archive,vault)
            row=audit_recovery(archive,vault,approved=True)[0]
            self.assertEqual(row.authenticated,1)
            self.assertIn("Authenticated all",row.status)
            missing=Vault()
            row=audit_recovery(archive,missing,approved=True)[0]
            self.assertIn("Missing",row.status)
            self.assertFalse(missing.keys)
            from cryptography.fernet import Fernet
            missing.store("memory-encryption-key",Fernet.generate_key().decode())
            self.assertIn("Authentication failed",audit_recovery(archive,missing,approved=True)[0].status)
            self.assertEqual(MemoryStore(root/"memory.db",vault).list()[0]["content"],"private value")
