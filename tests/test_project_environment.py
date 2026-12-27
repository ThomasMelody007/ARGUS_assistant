import tempfile,unittest
from pathlib import Path
from argus_assistant.project_environment import environment_report,LIMIT

class ProjectEnvironmentTests(unittest.TestCase):
    def test_manifest_and_environment_are_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            (root/"pyproject.toml").write_text('[project]\nrequires-python = ">=3.11"\ndependencies = ["one", "two"]\n')
            (root/"package.json").write_text('{"engines":{"node":">=20"},"dependencies":{"one":"1"},"secret":"DO_NOT_DISPLAY"}')
            (root/"requirements.txt").write_text("# example\n\npackage\n--index-url https://private.example/key\n")
            venv=root/".venv";venv.mkdir();(venv/"pyvenv.cfg").write_text("home = PRIVATE_PATH\nversion = 3.12.1\n")
            (venv/"Scripts").mkdir();(venv/"Scripts"/"python.exe").write_text("NOT EXECUTABLE")
            report=environment_report(root)
            self.assertIn("Declared Python constraint: >=3.11",report)
            self.assertIn("Recorded Python version: 3.12.1",report)
            self.assertIn("Declared Node constraint: >=20",report)
            self.assertIn("Regular interpreter file detected: yes",report)
            for excluded in ("DO_NOT_DISPLAY","PRIVATE_PATH","private.example","NOT EXECUTABLE"):
                self.assertNotIn(excluded,report)
    def test_malformed_oversize_and_no_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            (root/"pyproject.toml").write_text("bad = [")
            (root/"requirements.txt").write_bytes(b"x"*(LIMIT+1))
            report=environment_report(root)
            self.assertIn("Manifest could not be parsed",report)
            self.assertIn("requirements.txt: oversize",report)
            self.assertIn("package.json: absent",report)
