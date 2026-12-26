import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone, timedelta
from argus_assistant.planner import Planner

class Vault:
    def __init__(self):
        self.data = {}
    def get(self, key):
        return self.data.get(key)
    def store(self, key, value):
        self.data[key] = value

class PlannerTests(unittest.TestCase):
    def test_tasks_and_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault = Vault()
            path = Path(tmp) / "planner.db"
            planner = Planner(path, vault)
            now = datetime.now(timezone.utc)
            ident = planner.add("task", "Assignment", now - timedelta(days=1))
            planner.add("event", "Lecture", now + timedelta(hours=1))
            self.assertEqual(len(planner.due(now)), 1)
            self.assertEqual(len(planner.list("event")), 1)
            planner.set_done(ident)
            self.assertFalse(planner.due(now))
            self.assertTrue(Planner(path, vault).list("task")[0]["done"])
            self.assertNotIn(b"Assignment", path.read_bytes())
            self.assertTrue(planner.remove(ident))

    def test_invalid_event(self):
        with tempfile.TemporaryDirectory() as tmp:
            planner = Planner(Path(tmp) / "planner.db", Vault())
            with self.assertRaises(ValueError):
                planner.add("event", "No time")

    def test_assignments(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault = Vault()
            path = Path(tmp) / "planner.db"
            planner = Planner(path, vault)
            now = datetime.now(timezone.utc)
            ident = planner.add("assignment", "Report", now, "Research notes", "Security")
            self.assertEqual(planner.due(now)[0]["module"], "Security")
            self.assertEqual(planner.list("task"), [])
            with self.assertRaises(ValueError):
                planner.add("assignment", "Missing module", now)
            with self.assertRaises(ValueError):
                planner.add("assignment", "Missing deadline", module="Security")
            planner.set_done(ident)
            row = Planner(path, vault).list("assignment")[0]
            self.assertTrue(row["done"])
            self.assertEqual(row["module"], "Security")
            self.assertEqual(row["notes"], "Research notes")
            self.assertFalse(planner.due(now))
            self.assertNotIn(b"Security", path.read_bytes())

    def test_upcoming_deadlines_exclude_completed_and_overdue(self):
        with tempfile.TemporaryDirectory() as tmp:
            planner=Planner(Path(tmp)/"planner.db",Vault())
            now=datetime.now(timezone.utc)
            planner.add("task","Overdue",now-timedelta(days=1))
            planner.add("assignment","Upcoming",now+timedelta(days=2),module="Security")
            planner.add("task","Later",now+timedelta(days=8))
            ident=planner.add("task","Completed",now+timedelta(days=1))
            planner.set_done(ident)
            self.assertEqual([r["title"] for r in planner.upcoming(now)],["Upcoming"])
