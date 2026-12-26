import os,time
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant import cloud_ui
from argus_assistant.runtime import Runtime
from argus_assistant.config import Config

class Vault:
    def get(self,key):
        return "fixture-key"

class Provider:
    calls=[]
    def __init__(self,key,model):
        self.model=model
    def stream(self,prompt,approved,cancel):
        self.calls.append((prompt,approved))
        yield "Approved response"

def test_cloud_requires_confirmation(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    monkeypatch.setattr(cloud_ui,"Credentials",Vault)
    monkeypatch.setattr(cloud_ui,"OpenAIProvider",Provider)
    page=cloud_ui.CloudPage(runtime)
    Provider.calls.clear()
    try:
        page.model.setText("fixture")
        page.prompt.setPlainText("Only this text")
        page.submit()
        assert not Provider.calls and not page.busy
        runtime.config.set_external_allowed(True)
        page.prompt.setPlainText("Only this text")
        monkeypatch.setattr(QMessageBox,"question",lambda *a:QMessageBox.StandardButton.No)
        page.submit()
        assert not Provider.calls and not page.busy
        monkeypatch.setattr(QMessageBox,"question",lambda *a:QMessageBox.StandardButton.Yes)
        page.submit()
        deadline=time.monotonic()+3
        while page.busy and time.monotonic()<deadline:
            app.processEvents()
            page.poll()
            time.sleep(.01)
        assert Provider.calls==[("Only this text",True)]
        assert page.output.toPlainText()=="Approved response"
    finally:
        page.close()
        runtime.close()
