from datetime import date
from pathlib import Path
import tempfile,unittest
from argus_assistant.habits import Habits

class Vault:
    def __init__(self):self.keys={}
    def get(self,key):return self.keys.get(key)
    def store(self,key,value):self.keys[key]=value

class HabitTests(unittest.TestCase):
    def test_daily_streak_and_undo(self):
        with tempfile.TemporaryDirectory() as d:
            h=Habits(Path(d)/"habits.db",Vault())
            ident=h.add("Read")
            h.toggle(ident,date(2026,12,24))
            h.toggle(ident,date(2026,12,25))
            row=h.list(date(2026,12,26))[0]
            self.assertEqual(row["streak"],2)
            self.assertFalse(row["today"])
            h.toggle(ident,date(2026,12,26))
            self.assertEqual(h.list(date(2026,12,26))[0]["streak"],3)
            h.toggle(ident,date(2026,12,26))
            self.assertEqual(h.list(date(2026,12,26))[0]["last7"],2)
            self.assertTrue(h.remove(ident))
