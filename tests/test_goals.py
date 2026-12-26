import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from argus_assistant.goals import Goals
from argus_assistant.backup import create_backup, verify_backup


class Vault:
    def __init__(self): self.keys = {}
    def get(self, key): return self.keys.get(key)
    def store(self, key, value): self.keys[key] = value


class GoalTests(unittest.TestCase):
    def test_goal_lifecycle_and_backup(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            vault = Vault()
            goals = Goals(root / "goals.db", vault)
            today = date.today()
            ident = goals.save("Private goal", today - timedelta(days=1), "Private notes", 50)
            self.assertEqual(goals.list(today)[0]["status"], "Overdue")
            goals.save("Private goal", today, "Changed notes", 100, ident)
            restored = Goals(root / "goals.db", vault)
            self.assertEqual(restored.list()[0]["status"], "Complete")
            self.assertEqual(restored.list()[0]["notes"], "Changed notes")
            self.assertNotIn(b"Private goal", (root / "goals.db").read_bytes())
            self.assertEqual(create_backup(root, root / "backup.zip"), 1)
            self.assertEqual(verify_backup(root / "backup.zip"), 1)
            self.assertTrue(restored.remove(ident))
            self.assertEqual(goals.list(), [])

    def test_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            goals = Goals(Path(d) / "goals.db", Vault())
            for progress in (-1, 101, 1.5, True):
                with self.assertRaises(ValueError): goals.save("Goal", progress=progress)
            with self.assertRaises(ValueError): goals.save("Goal", target="tomorrow")
            with self.assertRaises(ValueError): goals.save("Goal", notes="x" * 4001)
