import tempfile,unittest
from pathlib import Path
from argus_assistant.file_search import search_names

class FileSearchTests(unittest.TestCase):
    def test_scoped_name_search_and_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"assignment one.txt").write_text("private text")
            (root/"assignment two").mkdir()
            (root/".hidden assignment").write_text("hidden")
            rows,truncated=search_names(root,"assignment")
            self.assertEqual({r.kind for r in rows},{"file","folder"})
            self.assertEqual(len(rows),2)
            self.assertFalse(truncated)
            rows,truncated=search_names(root,"assignment",limit=1)
            self.assertEqual(len(rows),1)
            self.assertTrue(truncated)
            with self.assertRaises(ValueError):search_names(root,"")
    def test_skip_external_symlink(self):
        with tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as outside:
            root=Path(d)
            (Path(outside)/"secret assignment").write_text("private")
            try:
                (root/"linked").symlink_to(outside,target_is_directory=True)
            except OSError:
                self.skipTest("Directory symlinks unavailable")
            rows,truncated=search_names(root,"assignment")
            self.assertEqual(rows,[])
