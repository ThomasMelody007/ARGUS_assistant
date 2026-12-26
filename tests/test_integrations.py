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
