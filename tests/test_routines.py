import tempfile,unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone,timedelta
from pathlib import Path
from argus_assistant.routines import Routines
from argus_assistant.backup import create_backup,verify_backup
from argus_assistant.memory import MemoryUnavailable

class Vault:
    def __init__(self):self.keys={}
    def get(self,key):return self.keys.get(key)
    def store(self,key,value):self.keys[key]=value

class RoutineTests(unittest.TestCase):
    def test_once_and_weekly_durable_claim(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"routines.db";vault=Vault()
            routines=Routines(path,vault)
            monday=datetime(2026,12,28,9,0,tzinfo=timezone.utc)
            routines.add_once("Private alarm",monday)
            routines.add_weekly("Private routine",9,0,[0,2])
            self.assertEqual(routines.claim_due(monday-timedelta(minutes=1)),0)
            self.assertEqual(routines.claim_due(monday),2)
            self.assertEqual(Routines(path,vault).claim_due(monday+timedelta(minutes=3)),0)
            self.assertEqual(routines.claim_due(monday+timedelta(days=2,minutes=14)),1)
            self.assertEqual(routines.claim_due(monday+timedelta(days=7,minutes=15)),0)
            self.assertNotIn(b"Private alarm",path.read_bytes())
            self.assertEqual(len(routines.list()),2)
            self.assertTrue(routines.remove(routines.list()[0]["id"]))
            self.assertEqual(len(routines.list()),1)

    def test_atomic_claim_and_missing_key_preservation(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"routines.db";vault=Vault()
            now=datetime(2026,12,28,9,0,tzinfo=timezone.utc)
            routines=Routines(path,vault)
            routines.add_once("Alarm",now)
            with ThreadPoolExecutor(max_workers=2) as pool:
                counts=list(pool.map(lambda _:Routines(path,vault).claim_due(now),range(2)))
            self.assertEqual(sum(counts),1)
            with self.assertRaises(MemoryUnavailable):Routines(path,Vault()).list()
            self.assertEqual(len(routines.list()),1)
            backup=Path(d)/"backup.zip"
            self.assertEqual(create_backup(path.parent,backup),1)
            self.assertEqual(verify_backup(backup),1)

    def test_reject_invalid_schedule(self):
        with tempfile.TemporaryDirectory() as d:
            routines=Routines(Path(d)/"routines.db",Vault())
            with self.assertRaises(ValueError):routines.add_once("Alarm",datetime(2026,12,28))
            for hour,minute,days in [(24,0,[0]),(9,60,[0]),(9,0,[]),(9,0,[7]),(True,0,[0])]:
                with self.assertRaises(ValueError):routines.add_weekly("Routine",hour,minute,days)
