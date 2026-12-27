import sys,tempfile,unittest
from pathlib import Path
from argus_assistant.project_scaffold import preview_project,create_project
from argus_assistant.test_runner import run_tests

class ScaffoldTests(unittest.TestCase):
    def test_preview_approval_and_actual_generated_test(self):
        with tempfile.TemporaryDirectory() as d:
            parent=Path(d).resolve()
            target,files=preview_project(parent,"My-Project")
            self.assertFalse(target.exists())
            self.assertIn("tests/test_app.py",files)
            with self.assertRaises(PermissionError):
                create_project(parent,"My-Project")
            self.assertFalse(target.exists())
            self.assertEqual(create_project(parent,"My-Project",True),target)
            self.assertTrue(all((target/f).is_file() for f in files))
            result=run_tests(target,sys.executable,"unittest",True)
            self.assertEqual(result.status,"completed",result.output)
            self.assertIn("Ran 1 test",result.output)
    def test_preserve_existing_folder_and_reject_invalid_names(self):
        with tempfile.TemporaryDirectory() as d:
            parent=Path(d).resolve()
            for invalid in ("../Escape","CON","COM1","with space","", "a"*61):
                with self.assertRaises(ValueError):
                    create_project(parent,invalid,True)
            existing=parent/"Existing";existing.mkdir()
            marker=existing/"app.py";marker.write_text("keep me")
            with self.assertRaises(FileExistsError):
                create_project(parent,"Existing",True)
            self.assertEqual(marker.read_text(),"keep me")
            self.assertFalse((existing/"tests").exists())
