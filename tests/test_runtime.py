import logging
import tempfile
import unittest
from pathlib import Path
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime

class RuntimeTests(unittest.TestCase):
    def test_runtime_lifecycle(self):
        with tempfile.TemporaryDirectory() as temp:
            config = Config(Path(temp))
            try:
                runtime = Runtime.start(config)
                try:
                    self.assertTrue(config.database.exists())
                    self.assertEqual(runtime.tasks.submit(sum, [2, 3]).result(timeout=2), 5)
                finally:
                    runtime.close()
                self.assertIn("Application started", (config.root / "application.log").read_text())
            finally:
                logger = logging.getLogger("argus")
                for handler in list(logger.handlers):
                    logger.removeHandler(handler)
                    handler.close()
