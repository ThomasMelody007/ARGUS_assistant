import tempfile, unittest
from pathlib import Path
from argus_assistant.storage import set_setting,get_setting
from argus_assistant.encrypted_backup import create_encrypted_backup,verify_encrypted_backup,restore_encrypted_backup

class TestEncryptedBackup(unittest.TestCase):
    def test_roundtrip_wrong_password_tamper_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            set_setting(root/"settings.db","theme","secret fixture setting")
            target=root/"backup.argusbackup"
            password="local fixture passphrase"
            self.assertEqual(create_encrypted_backup(root,target,password),1)
            self.assertNotIn(b"secret fixture setting",target.read_bytes())
            self.assertEqual(verify_encrypted_backup(target,password),1)
            with self.assertRaises(ValueError):verify_encrypted_backup(target,"wrong fixture secret")
            with self.assertRaises(PermissionError):restore_encrypted_backup(target,password,root,"recover")
            self.assertFalse((root/"recover").exists())
            self.assertEqual(restore_encrypted_backup(target,password,root,"recover",True),1)
            self.assertEqual(get_setting(root/"recover"/"settings.db","theme"),"secret fixture setting")
            tampered=root/"tampered.argusbackup"
            altered=bytearray(target.read_bytes())
            altered[-1]^=1
            tampered.write_bytes(altered)
            with self.assertRaises(ValueError):restore_encrypted_backup(tampered,password,root,"bad",True)
            self.assertFalse((root/"bad").exists())
