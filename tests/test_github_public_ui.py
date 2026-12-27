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

def test_authorized_token_vault_and_per_request_approval(tmp_path,monkeypatch):
    from test_preferences import FakeVault
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/"app"))
    vault=FakeVault()
    accesses=[]
    vault.delete=lambda key:vault.values.pop(key,None)
    def credentials():
        accesses.append(True)
        return vault
    monkeypatch.setattr("argus_assistant.github_public_ui.Credentials",credentials)
    calls=[]
    token="github_pat_"+"b"*30
    def fetch(self,name,approved=False):
        calls.append((name,approved))
        return RepositorySnapshot(name,"main",0,0,0,False,None,"2026-01-01T00:00:00+00:00",True)
    monkeypatch.setattr("argus_assistant.github_public_ui.AuthorizedGitHubClient.fetch",fetch)
    dialog=PublicGitHubDialog(runtime,authenticated=True)
    try:
        dialog.token.setText(token)
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.No)
        dialog.store_token()
        assert not accesses and not vault.values
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        dialog.store_token()
        assert vault.get(dialog.KEY)==token
        assert not dialog.token.text()
        accesses.clear()
        dialog.repo.setText("owner/private")
        dialog.collect()
        assert not accesses and not calls
        runtime.config.set_external_allowed(True)
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.No)
        dialog.collect()
        assert not accesses and not calls
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        dialog.collect()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert accesses and calls==[("owner/private",True)]
        assert "Visibility: private" in dialog.output.toPlainText()
        assert token not in dialog.output.toPlainText()
        dialog.delete_token()
        assert not vault.values
    finally:
        dialog.timer.stop()
        dialog.close()
        runtime.close()
