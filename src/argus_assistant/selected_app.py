"""User-selected local executable, never an AI-provided command."""
from pathlib import Path
import subprocess,sys
from .file_management import _regular_path
from .computer import _close_visible_windows

def executable_path(path):
    candidate=Path(path)
    if not candidate.is_absolute() or candidate.suffix.casefold()!=".exe":
        raise ValueError("Select an absolute local .exe file.")
    return _regular_path(candidate)

class SelectedApp:
    def __init__(self):
        self.path=None
        self.child=None

    def running(self):
        return self.child is not None and self.child.poll() is None

    def launch(self,path,approved=False):
        if approved is not True:
            raise PermissionError("Explicit app launch approval required.")
        if self.running():
            raise RuntimeError("The previously tracked application is still running.")
        candidate=executable_path(path)
        if sys.platform!="win32":
            raise RuntimeError("Windows executable launch unavailable.")
        child=subprocess.Popen([str(candidate)],cwd=str(candidate.parent),shell=False,close_fds=True)
        self.child=child
        self.path=candidate
        return child.pid

    def close(self,approved=False):
        if approved is not True:
            raise PermissionError("Explicit app closure approval required.")
        if not self.running():
            return 0
        return _close_visible_windows(self.child)
