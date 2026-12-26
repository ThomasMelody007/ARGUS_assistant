import tempfile,unittest,subprocess,shutil
from pathlib import Path
from argus_assistant.git_status import git_status

class GitStatusTests(unittest.TestCase):
    def test_readonly_status_and_explicit_approval(self):
        if not shutil.which("git"):
            self.skipTest("Git unavailable")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaises(PermissionError):git_status(root)
            with self.assertRaises(ValueError):git_status(root,True)
            subprocess.run(["git","init",str(root)],check=True,capture_output=True)
            (root/"main.py").write_text("print('fixture')",encoding="utf-8")
            subprocess.run(["git","-C",str(root),"add","main.py"],check=True,capture_output=True)
            before=(root/".git"/"index").read_bytes()
            result=git_status(root,True)
            self.assertIn("main.py",result)
            self.assertEqual((root/".git"/"index").read_bytes(),before)
