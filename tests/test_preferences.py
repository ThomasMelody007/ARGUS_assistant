import tempfile,unittest
from pathlib import Path
from argus_assistant.memory import MemoryStore
from argus_assistant.preferences import read_preferences,save_preferences,preference_context,CATEGORY

class FakeVault:
    def __init__(self):self.values={}
    def get(self,key):return self.values.get(key)
    def store(self,key,value):self.values[key]=value

class PreferenceTests(unittest.TestCase):
    def test_encrypted_update_clear_and_preserve_other_memory(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"memory.db";vault=FakeVault()
            store=MemoryStore(path,vault)
            other=store.save("Personal note","Do not change")
            save_preferences(store,{"Distance units":"Both","Response detail":"Detailed"})
            restored=MemoryStore(path,vault)
            self.assertEqual(read_preferences(restored),{"Distance units":"Both","Response detail":"Detailed"})
            self.assertNotIn(b"Detailed",path.read_bytes())
            save_preferences(restored,{"Response detail":"Concise","Distance units":None})
            self.assertEqual(read_preferences(restored),{"Response detail":"Concise"})
            self.assertTrue(any(r["id"]==other for r in restored.list()))
            self.assertEqual(len([r for r in restored.list() if r["category"]==CATEGORY]),1)
            self.assertIn("Response detail: Concise",preference_context(read_preferences(restored)))
    def test_validation_atomic_and_imported_invalid_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            store=MemoryStore(Path(d)/"memory.db",FakeVault())
            save_preferences(store,{"Temperature units":"Celsius"})
            with self.assertRaises(ValueError):
                save_preferences(store,{"Temperature units":"Fahrenheit","Date format":"invalid"})
            store.save("Unknown","untrusted",CATEGORY)
            self.assertEqual(read_preferences(store),{"Temperature units":"Celsius"})
            with self.assertRaises(ValueError):preference_context({"Response detail":"arbitrary instruction"})
