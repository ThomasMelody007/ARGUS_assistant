import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.memory import MemoryStore
from argus_assistant.preferences import read_preferences
from argus_assistant.preferences_ui import PreferencesDialog
from test_preferences import FakeVault

def test_preferences_persist_and_review(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    store=MemoryStore(tmp_path/"memory.db",FakeVault())
    prompts=[]
    dialog=PreferencesDialog(store,prompts.append)
    try:
        dialog.fields["Distance units"].setCurrentText("Both")
        assert read_preferences(store)=={}
        dialog.persist()
        assert read_preferences(store)=={"Distance units":"Both"}
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.No)
        dialog.handoff()
        assert not prompts
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        dialog.handoff()
        assert "Distance units: Both" in prompts[0]
        dialog.fields["Distance units"].setCurrentText("Not set")
        dialog.persist()
        assert not read_preferences(store)
    finally:
        dialog.close()
