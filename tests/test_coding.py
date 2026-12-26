import tempfile
import unittest
from pathlib import Path
from argus_assistant.coding import inventory, read_source

class CodingTests(unittest.TestCase):
    def test_inventory_and_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "project"
            root.mkdir()
            (root / "main.py").write_text("print(1)")
            (root / "token.py").write_text("secret")
            (root / ".git").mkdir()
            (root / ".git" / "internal.py").write_text("hidden")
            (Path(tmp) / "outside.py").write_text("outside")
            self.assertEqual([f.relative_path for f in inventory(root)], ["main.py"])
            self.assertEqual(read_source(root, "main.py"), "print(1)")
            for path in ("../outside.py", "token.py", ".git/internal.py"):
                with self.assertRaises(ValueError):
                    read_source(root, path)
