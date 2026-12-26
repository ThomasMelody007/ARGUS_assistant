import tempfile, unittest, os
from pathlib import Path
from argus_assistant.document_discovery import discover


class DiscoveryTests(unittest.TestCase):
    def test_supported_names_and_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'lecture.PDF').write_text('not read')
            (root/'notes.md').write_text('not read')
            (root/'program.exe').write_text('excluded')
            (root/'.private').mkdir()
            (root/'.private'/'secret.txt').write_text('excluded')
            (root/'nested').mkdir()
            (root/'nested'/'data.xlsx').write_text('not read')
            os.utime(root/'notes.md',(1000,1000))
            os.utime(root/'lecture.PDF',(2000,2000))
            os.utime(root/'nested'/'data.xlsx',(3000,3000))
            rows,limited=discover(root)
            self.assertEqual([r[0] for r in rows],['nested/data.xlsx','lecture.PDF','notes.md'])
            self.assertFalse(limited)
            self.assertTrue(discover(root,limit=1)[1])
            self.assertTrue(discover(root,scan_limit=1)[1])
            with self.assertRaises(ValueError): discover(root,limit=0)

    def test_no_symlink_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'root'; root.mkdir()
            outside=Path(d)/'outside'; outside.mkdir()
            (outside/'secret.txt').write_text('secret')
            try: (root/'linked').symlink_to(outside,target_is_directory=True)
            except OSError: self.skipTest('Symlink creation not permitted on runner')
            self.assertEqual(discover(root)[0],[])
