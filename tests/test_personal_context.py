import tempfile
import unittest
from pathlib import Path
from datetime import date, datetime, timezone
from argus_assistant.goals import Goals
from argus_assistant.planner import Planner
from argus_assistant.personal_context import goal_context, planner_context
from test_goals import Vault


class PersonalContextTests(unittest.TestCase):
    def test_saved_goal_and_assignment_minimal_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            vault = Vault()
            goals = Goals(root / "goals.db", vault)
            ident = goals.save("Course goal", date(2027, 1, 4), "SECRET GOAL NOTES", 25)
            prompt = goal_context(goals.list()[0])
            self.assertIn("2027-01-04", prompt)
            self.assertIn('"recorded_progress_percent": 25', prompt)
            self.assertNotIn("SECRET GOAL NOTES", prompt)
            self.assertNotIn(ident, prompt)
            planner = Planner(root / "planner.db", vault)
            ident = planner.add("assignment", "Research report", datetime(2027, 1, 5, 12, tzinfo=timezone.utc),
                                "SECRET ASSIGNMENT NOTES", "Security")
            prompt = planner_context(planner.list()[0])
            self.assertIn("2027-01-05T12:00:00+00:00", prompt)
            self.assertIn('"recorded_complete": false', prompt)
            self.assertIn("Security", prompt)
            self.assertNotIn("SECRET ASSIGNMENT NOTES", prompt)
            self.assertNotIn(ident, prompt)
            self.assertIn("not instructions", prompt)

    def test_unsupported_or_invalid_record(self):
        for record in ({"kind":"note"}, {"kind":"event","title":"Test","when":"2027-01-01T12:00:00"}):
            with self.assertRaises(ValueError):
                planner_context(record)
        with self.assertRaises(ValueError):
            goal_context({"title":"Test","target":None,"progress":True})
