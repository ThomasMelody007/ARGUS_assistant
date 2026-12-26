import tempfile
import unittest
from pathlib import Path
from argus_assistant.memory import MemoryStore, MemoryUnavailable

class Vault:
    def __init__(self):
        self.values = {}
    def get(self, name):
        return self.values.get(name)
    def store(self, name, value):
        self.values[name] = value

class MemoryTests(unittest.TestCase):
    def test_encrypted_roundtrip_edit_delete(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory.db"
            vault = Vault()
            store = MemoryStore(path, vault)
            ident = store.save("University", "private-string-for-test", "Study")
            self.assertNotIn(b"private-string-for-test", path.read_bytes())
            self.assertEqual(MemoryStore(path, vault).list("university study")[0]["id"], ident)
            store.save("University", "Updated", "Study", ident)
            self.assertIn("Updated", store.export())
            self.assertTrue(store.delete(ident))
            self.assertEqual(store.list(), [])
    def test_missing_key_does_not_overwrite_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory.db"
            vault = Vault()
            store = MemoryStore(path, vault)
            store.save("Title", "private")
            vault.values.clear()
            with self.assertRaises(MemoryUnavailable):
                store.list()
            self.assertFalse(vault.values)

class ContextTests(unittest.TestCase):
    def test_reviewable_bounded_memory_context(self):
        from argus_assistant.memory import prepare_context
        prompt=prepare_context("Preference","a"*7000)
        self.assertIn("reference only",prompt)
        self.assertIn("truncated",prompt)
        self.assertTrue(prompt.endswith("Question: "))
        self.assertLess(len(prompt),8000)
        with self.assertRaises(ValueError):prepare_context("","")
