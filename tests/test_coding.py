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

    def test_static_analysis_does_not_execute(self):
        from argus_assistant.coding import python_analysis
        with tempfile.TemporaryDirectory() as d:
            marker=Path(d)/"must-not-exist.txt"
            source=f"from pathlib import Path\nPath({str(marker)!r}).write_text('not executed')\ndef example():\n    return 1\n"
            self.assertIn("1 function(s)",python_analysis(source))
            self.assertFalse(marker.exists())
            self.assertIn("syntax check failed",python_analysis("return 1"))
            self.assertIn("syntax check failed",python_analysis("def broken(\n"))
            with self.assertRaises(ValueError):python_analysis("x"*300000)
