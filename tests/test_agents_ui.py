import os,time
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.agents import AgentRegistry
from argus_assistant.agents_ui import AgentsPage
from argus_assistant.security import Action,Risk
from argus_assistant.runtime import Runtime
from argus_assistant.config import Config

def test_explicit_sensitive_agent_approval(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    calls=[]
    page=AgentsPage(runtime,AgentRegistry({"Sensitive test":Action(Risk.SENSITIVE,lambda:calls.append(1) or "test result")}))
    try:
        monkeypatch.setattr(QMessageBox,"question",lambda *a:QMessageBox.StandardButton.No)
        page.start()
        assert not calls and page.future is None
        monkeypatch.setattr(QMessageBox,"question",lambda *a:QMessageBox.StandardButton.Yes)
        page.start()
        deadline=time.monotonic()+3
        while page.future is not None and time.monotonic()<deadline:
            app.processEvents()
            page.poll()
            time.sleep(.01)
        assert page.future is None and calls==[1]
        assert page.output.toPlainText()=="test result"
    finally:
        page.close()
        runtime.close()
