import unittest
import tempfile
from pathlib import Path
from argus_assistant.config import Config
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

    def test_persisted_quiet_preference(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            config=Config(root)
            self.assertFalse(config.notification_quiet())
            config.set_notification_quiet(True)
            self.assertTrue(Config(root).notification_quiet())
            with self.assertRaises(ValueError):config.set_notification_quiet("false")
            self.assertTrue(config.notification_quiet())
            config.set_notification_quiet(False)
            self.assertFalse(Config(root).notification_quiet())
