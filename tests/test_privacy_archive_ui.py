import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.runtime import Runtime
from argus_assistant.config import Config
from argus_assistant.ui import MainWindow
from argus_assistant.privacy_lock import PrivacyLock
from argus_assistant.chat_archive import ChatArchive
from argus_assistant.archive_ui import ArchivePage

class Vault:
    def __init__(self):self.keys={}
    def get(self,key):return self.keys.get(key)
    def store(self,key,value):self.keys[key]=value
    def delete(self,key):del self.keys[key]

def test_workspace_lock_hides_and_restores_with_pin(tmp_path):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    window=MainWindow(runtime)
    vault=Vault()
    PrivacyLock(vault).set_pin("123456")
    try:
        window.show()
        app.processEvents()
        runtime.config.set_privacy_lock_enabled(True)
        window.lock_workspace()
        assert window._locked and window.centralWidget().isHidden()
        assert window.voice_page.workspace_locked and window.voice_page.cancel.is_set()
        window.notify("Private task notification")
        assert "Private task" not in window.statusBar().currentMessage()
        assert window.notifications.items()[0][1]=="Private task notification"
        window.show_notifications()  # cannot open a modal history dialog while locked
        dialog=window._lock_dialog
        dialog.vault_factory=lambda:vault
        dialog.reject()
        assert window._locked
        dialog.pin.setText("111111")
        dialog.unlock()
        assert not dialog.button.isEnabled() and window._locked
        dialog.enable()
        dialog.pin.setText("123456")
        dialog.unlock()
        app.processEvents()
        assert not window._locked and not window.centralWidget().isHidden()
        assert not window.voice_page.workspace_locked
        window.notify("Unlocked notification")
        assert "Unlocked notification" in window.statusBar().currentMessage()
    finally:
        window.close()
        runtime.close()

def test_local_archive_restore_without_sending(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    window=MainWindow(runtime)
    page=ArchivePage(runtime,window.chat_page,lambda:None)
    page.archive=ChatArchive(tmp_path/"chat.db",Vault())
    try:
        window.chat_page.history=[{"role":"user","content":"Saved message"}]
        page.name.setText("Local chat")
        page.save()
        assert page.records.count()==1
        window.chat_page.history=[]
        page.records.setCurrentRow(0)
        monkeypatch.setattr(QMessageBox,"question",lambda *a:QMessageBox.StandardButton.Yes)
        page.restore()
        assert window.chat_page.history==[{"role":"user","content":"Saved message"}]
        assert not window.chat_page.busy
    finally:
        page.close()
        window.close()
        runtime.close()
