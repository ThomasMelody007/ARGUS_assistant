import tempfile,unittest
from pathlib import Path
from argus_assistant.config import Config

class PrivacyModeTests(unittest.TestCase):
    def test_default_off_and_persistent_explicit_opt_in(self):
        with tempfile.TemporaryDirectory() as d:
            config=Config(Path(d))
            self.assertFalse(config.external_allowed())
            config.set_external_allowed(True)
            self.assertTrue(Config(Path(d)).external_allowed())
            config.set_external_allowed(False)
            self.assertFalse(config.external_allowed())
            with self.assertRaises(ValueError):config.set_external_allowed("yes")
