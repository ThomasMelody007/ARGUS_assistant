import shutil
import subprocess
import pytest
from PySide6.QtWidgets import QFileDialog
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.git_status_ui import GitStatusPage


def test_read_recent_commits_and_status(tmp_path,monkeypatch):
    if not shutil.which("git"):
        pytest.skip("Git unavailable")
    root=tmp_path/"repo";root.mkdir()
    def git(*args):
        subprocess.run(["git","-C",str(root),*args],check=True,capture_output=True)
    git("init")
    git("-c","user.name=Fixture","-c","user.email=fixture@example.invalid",
        "commit","--allow-empty","-m","Fixture local history")
    runtime=Runtime.start(Config(tmp_path/"app"))
    page=GitStatusPage(runtime)
    try:
        assert not page.history.isEnabled()
        monkeypatch.setattr(QFileDialog,"getExistingDirectory",lambda *args:str(root))
        page.select()
        assert page.history.isEnabled()
        page.history.click()
        assert not page.history.isEnabled()
        page.future.result(timeout=10)
        page.poll()
        assert "Fixture local history" in page.output.toPlainText()
        assert "maximum 30" in page.status.text()
        page.refresh.click()
        page.future.result(timeout=10)
        page.poll()
        assert "tracked Git status" in page.status.text()
        assert "Fixture local history" not in page.output.toPlainText()
    finally:
        page.timer.stop()
        page.close()
        runtime.close()
