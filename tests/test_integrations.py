import json
import tempfile
import unittest
from pathlib import Path
from argus_assistant.integrations import load_snapshot

class IntegrationTests(unittest.TestCase):
    def test_system_export_ignores_identifiers(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"data.json"
            p.write_text(json.dumps({"system":{"cpu":25,"ram":60,"machine":"private","time":1750000000}}))
            s=load_snapshot(p,"ARGUS System")
            self.assertEqual(s.metrics,{"cpu_percent":25,"ram_percent":60})
            self.assertIsNotNone(s.timestamp)
    def test_protocol_only_allowed_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"data.json"
            p.write_text(json.dumps({"schema":"argus.snapshot.v1","application":"ARGUS Performance","timestamp":"2026-12-26T10:00:00Z","metrics":{"sessions":5,"user_name":"private"}}))
            s=load_snapshot(p,"ARGUS Performance")
            self.assertEqual(s.metrics,{"sessions":5})
            with self.assertRaises(ValueError):
                load_snapshot(p,"ARGUS Sentinel")

class ArchiveTests(unittest.TestCase):
    def test_retained_latest_approval_and_context(self):
        from argus_assistant.integrations import SnapshotArchive,prepare_snapshot_context
        from argus_assistant.briefing import build_briefing
        class Vault:
            def __init__(self):self.values={}
            def get(self,key):return self.values.get(key)
            def store(self,key,value):self.values[key]=value
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"export.json"
            vault=Vault()
            db=Path(tmp)/"integrations.db"
            archive=SnapshotArchive(db,vault)
            data={"schema":"argus.snapshot.v1","application":"ARGUS Performance","timestamp":"2026-12-26T10:00:00Z","metrics":{"sessions":5,"weekly_running_km":12.5,"weekly_rowing_km":-1,"user_name":"private"}}
            p.write_text(json.dumps(data))
            snapshot=load_snapshot(p,"ARGUS Performance")
            self.assertEqual(snapshot.metrics,{"sessions":5,"weekly_running_km":12.5})
            with self.assertRaises(PermissionError):archive.save(snapshot)
            self.assertFalse(db.exists())
            archive.save(snapshot,True)
            data["metrics"]["sessions"]=6
            p.write_text(json.dumps(data))
            archive.save(load_snapshot(p,"ARGUS Performance"),True)
            saved=archive.list()
            self.assertEqual(len(saved),1)
            self.assertEqual(saved[0].metrics["sessions"],6)
            self.assertNotIn(b"weekly_running_km",db.read_bytes())
            draft=prepare_snapshot_context(saved)
            self.assertIn("not current telemetry",draft)
            self.assertNotIn("private",draft)
            briefing=build_briefing(sections={"partners"},partners=archive)
            self.assertIn("ARGUS Performance",briefing)
            self.assertIn("source unverified",briefing)
            with self.assertRaises(PermissionError):archive.remove("ARGUS Performance")
            archive.remove("ARGUS Performance",True)
            self.assertEqual(archive.list(),[])
