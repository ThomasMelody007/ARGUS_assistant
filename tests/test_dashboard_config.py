import tempfile
import unittest
from pathlib import Path
from argus_assistant.config import Config

class DashboardTests(unittest.TestCase):
    def test_persist_card_preference(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Config(Path(tmp))
            self.assertTrue(config.dashboard_card("ai"))
            config.set_dashboard_card("ai", False)
            self.assertFalse(Config(Path(tmp)).dashboard_card("ai"))
            with self.assertRaises(ValueError):
                config.set_dashboard_card("invalid", True)
