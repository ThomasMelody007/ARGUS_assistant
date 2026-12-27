import tempfile
import unittest
from pathlib import Path
from argus_assistant.config import Config


class MemoryPermissionsTests(unittest.TestCase):
    def test_independent_persistent_gates(self):
        with tempfile.TemporaryDirectory() as directory:
            config=Config(Path(directory))
            self.assertTrue(config.memory_permission("draft"))
            self.assertTrue(config.memory_permission("embeddings"))
            config.set_memory_permission("draft",False)
            reopened=Config(config.root)
            self.assertFalse(reopened.memory_permission("draft"))
            self.assertTrue(reopened.memory_permission("embeddings"))
            reopened.set_memory_permission("embeddings",False)
            reopened.set_memory_permission("draft",True)
            self.assertTrue(config.memory_permission("draft"))
            self.assertFalse(config.memory_permission("embeddings"))
            for scope,value in (("cloud",True),("draft","true"),("draft",1)):
                with self.assertRaises(ValueError):
                    config.set_memory_permission(scope,value)
            with self.assertRaises(ValueError):
                config.memory_permission("unknown")
