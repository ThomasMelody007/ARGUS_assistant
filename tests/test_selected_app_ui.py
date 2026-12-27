import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication,QMessageBox,QFileDialog
from argus_assistant.selected_app_ui import SelectedAppDialog

class Session:
    path=None
    def __init__(self):self.calls=[];self.active=False
    def running(self):return self.active
    def launch(self,path,approved=False):
        self.calls.append(("launch",path,approved));self.path=path;self.active=True
    def close(self,approved=False):
        self.calls.append(("close",approved));self.active=False;return 1

def test_selected_executable_requires_confirmation(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    path=(tmp_path/"fixture.exe").resolve()
    path.write_bytes(b"fixture, never executes")
    session=Session();dialog=SelectedAppDialog(session)
    try:
        monkeypatch.setattr(QFileDialog,"getOpenFileName",lambda *a:(str(path),""))
        monkeypatch.setattr(QMessageBox,"exec",lambda self:QMessageBox.StandardButton.No)
        dialog.launch()
        assert not session.calls
        monkeypatch.setattr(QMessageBox,"exec",lambda self:QMessageBox.StandardButton.Yes)
        dialog.launch()
        assert session.calls==[("launch",path,True)]
        assert not dialog.choose.isEnabled()
        monkeypatch.setattr(QMessageBox,"exec",lambda self:QMessageBox.StandardButton.No)
        dialog.close_selected()
        assert len(session.calls)==1
        monkeypatch.setattr(QMessageBox,"exec",lambda self:QMessageBox.StandardButton.Yes)
        dialog.close_selected()
        assert session.calls[-1]==("close",True)
        assert dialog.choose.isEnabled()
    finally:
        dialog.close()
