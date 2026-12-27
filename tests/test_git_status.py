import tempfile,unittest,subprocess,shutil
from pathlib import Path
from argus_assistant.git_status import git_status,git_history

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

    def test_local_history_is_bounded_and_read_only(self):
        if not shutil.which("git"):
            self.skipTest("Git unavailable")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def git(*args):
                return subprocess.run(["git","-C",str(root),*args],check=True,capture_output=True)
            git("init")
            for i in range(32):
                git("-c","user.name=Fixture","-c","user.email=fixture@example.invalid",
                    "commit","--allow-empty","-m",f"Local change {i}")
            before=(root/".git"/"HEAD").read_bytes()
            with self.assertRaises(PermissionError):git_history(root)
            history=git_history(root,True).splitlines()
            self.assertEqual(len(history),30)
            self.assertTrue(history[0].endswith("Local change 31"))
            self.assertTrue(history[-1].endswith("Local change 2"))
            self.assertEqual((root/".git"/"HEAD").read_bytes(),before)
