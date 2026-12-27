from pathlib import Path
import tempfile
import unittest
from argus_assistant.config import Config

class MicrophonePermissionTests(unittest.TestCase):
    def test_manual_default_and_revocation_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=Config(Path(tmp))
            self.assertTrue(config.microphone_allowed())
            config.set_microphone_allowed(False)
            self.assertFalse(Config(Path(tmp)).microphone_allowed())
            with self.assertRaises(ValueError):config.set_microphone_allowed("true")
