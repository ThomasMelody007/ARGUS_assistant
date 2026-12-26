import unittest
from argus_assistant.reminders import ReminderTracker

class Planner:
    rows=[]
    def due(self,now=None):
        return self.rows

class ReminderTests(unittest.TestCase):
    def test_due_task_once_per_session_until_no_longer_due(self):
        p=Planner()
        tracker=ReminderTracker()
        p.rows=[{"id":"a"}]
        self.assertEqual(tracker.check(p),1)
        self.assertEqual(tracker.check(p),0)
        p.rows=[{"id":"a"},{"id":"b"}]
        self.assertEqual(tracker.check(p),1)
        p.rows=[]
        self.assertEqual(tracker.check(p),0)
        p.rows=[{"id":"a"}]
        self.assertEqual(tracker.check(p),1)
