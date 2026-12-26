import unittest
from datetime import datetime,timezone
from argus_assistant.notifications import NotificationCenter


class NotificationTests(unittest.TestCase):
    def test_bounded_newest_first_and_clear(self):
        storage=NotificationCenter(limit=2)
        stamp=datetime(2026,12,26,tzinfo=timezone.utc)
        storage.add("First",stamp)
        storage.add("Second",stamp)
        storage.add("Third",stamp)
        storage.add(" ",stamp)
        self.assertEqual(storage.items(),[(stamp.isoformat(),"Third"),(stamp.isoformat(),"Second")])
        storage.clear()
        self.assertEqual(storage.items(),[])
