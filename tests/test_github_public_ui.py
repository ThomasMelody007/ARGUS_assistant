import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.github_public import RepositorySnapshot
from argus_assistant.github_public_ui import PublicGitHubDialog

def test_public_lookup_permission_and_identity(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    calls=[]
    class Client:
        def fetch(self,name,approved=False):
            calls.append((name,approved))
            return RepositorySnapshot(name,"main",3,2,1,False,None,"2026-01-01T00:00:00+00:00")
    dialog=PublicGitHubDialog(runtime,client=Client())
    try:
        dialog.repo.setText("https://github.com/octocat/Hello-World.git")
        dialog.collect()
        assert not calls
        runtime.config.set_external_allowed(True)
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.No)
        dialog.collect()
        assert not calls
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        dialog.collect()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert calls==[("octocat/Hello-World",True)]
        assert "Default branch: main" in dialog.output.toPlainText()
        assert "Open issues and pull requests: 1" in dialog.output.toPlainText()
        assert dialog.open.isEnabled()
    finally:
        dialog.timer.stop()
        dialog.close()
        runtime.close()
