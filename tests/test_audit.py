import unittest,tempfile
from pathlib import Path
from argus_assistant.audit import recent_activity

class AuditTests(unittest.TestCase):
    def test_bounded_recent_log(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(recent_activity(d),[])
            (Path(d)/"application.log").write_text("first\nsecond\nthird",encoding="utf-8")
            self.assertEqual(recent_activity(d,2),["second","third"])
            with self.assertRaises(ValueError):recent_activity(d,1000)
