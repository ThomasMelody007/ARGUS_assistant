import tempfile,unittest
from pathlib import Path
from argus_assistant.memory import MemoryStore
from argus_assistant.privacy_inventory import inventory,erase_records

class Vault:
    def __init__(self):self.keys={}
    def get(self,name):return self.keys.get(name)
    def store(self,name,value):self.keys[name]=value

class TestPrivacyInventory(unittest.TestCase):
    def test_scoped_review_no_delete_on_change(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve()
            vault=Vault()
            store=MemoryStore(root/"memory.db",vault)
            ident=store.save("first","fixture")
            other=MemoryStore(root/"goals.db",vault,key_name="goals-encryption-key")
            other.save("goal","untouched")
            review=next(row for name,row,status in inventory(root) if name=="memory.db")
            self.assertEqual(review.records,1)
            with self.assertRaises(PermissionError):erase_records(root,review,"ERASE memory.db")
            with self.assertRaises(PermissionError):erase_records(root,review,"wrong",approved=True)
            store.save("edited","new fixture",memory_id=ident)
            with self.assertRaises(ValueError):erase_records(root,review,"ERASE memory.db",approved=True)
            review=next(row for name,row,status in inventory(root) if name=="memory.db")
            self.assertEqual(erase_records(root,review,"ERASE memory.db",approved=True),(1,0))
            self.assertFalse(store.list())
            self.assertEqual(len(other.list()),1)
            self.assertIn("memory-encryption-key",vault.keys)
