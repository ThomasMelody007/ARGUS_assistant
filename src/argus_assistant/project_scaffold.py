"""Fixed local Python starter; never installs, executes, overwrites or pushes."""
from pathlib import Path
import re
from .file_management import _regular_path,create_folder

FILES={
    "app.py": '''def main():
    print("Hello from your ARGUS Python project!")


if __name__ == "__main__":
    main()
''',
    "tests/test_app.py": '''import subprocess
import sys
import unittest
from pathlib import Path


class AppTests(unittest.TestCase):
    def test_greeting(self):
        app = Path(__file__).resolve().parents[1] / "app.py"
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(app)],
            capture_output=True, text=True, timeout=10, check=True,
        )
        self.assertEqual(result.stdout.strip(), "Hello from your ARGUS Python project!")
''',
    "README.md": '''# Python starter

A standard-library project created locally with ARGUS Assistant.

Run: `python app.py`

Test: `python -m unittest discover -s tests`

There are no third-party dependencies. Review code before executing it.
''',
    ".gitignore": '''__pycache__/
*.pyc
.venv/
.env
.pytest_cache/
''',
}

def preview_project(parent,name):
    parent=_regular_path(parent,True)
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,59}",name):
        raise ValueError("Use 1–60 ASCII letters, numbers, underscores or hyphens; start with a letter.")
    if name.upper() in {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}:
        raise ValueError("Reserved project name.")
    target=parent/name
    if target.exists() or target.is_symlink():
        raise FileExistsError("Project destination already exists.")
    return target,tuple(FILES)

def create_project(parent,name,approved=False):
    if approved is not True:
        raise PermissionError("Explicit project creation approval required.")
    target,_=preview_project(parent,name)
    target=create_folder(target.parent,target.name,approved=True)
    # Never roll back by deleting a folder that might have changed concurrently.
    # On a partial failure the new folder is retained for manual inspection.
    (target/"tests").mkdir(exist_ok=False)
    for relative,content in FILES.items():
        path=target/relative
        _regular_path(path.parent,True)
        with path.open("x",encoding="utf-8",newline="\n") as out:
            out.write(content)
    return target
