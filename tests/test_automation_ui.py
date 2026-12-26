import os,time
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.automation_ui import AutomationPage,SkillPage
from argus_assistant.agents import AgentRegistry
from argus_assistant.security import Action,Risk
from argus_assistant.runtime import Runtime
from argus_assistant.config import Config
from argus_assistant.storage import get_setting

def test_approved_skill_install_run_remove(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    page=AutomationPage(runtime)
    catalogue=SkillPage(runtime,page.refresh)
    page.registry=AgentRegistry({"System monitoring":Action(Risk.READ_LOCAL,lambda:"system summary")})
    try:
        assert not page.start_button.isEnabled()
        monkeypatch.setattr(QMessageBox,"question",lambda *a:QMessageBox.StandardButton.Yes)
        catalogue.builtin()
        assert page.start_button.isEnabled()
        assert not page.enabled.isChecked()
        page.start()
        deadline=time.monotonic()+3
        while page.future is not None and time.monotonic()<deadline:
            app.processEvents()
            page.poll()
            time.sleep(.01)
        assert page.output.toPlainText()=="system summary"
        catalogue.remove()
        assert not page.start_button.isEnabled()
        assert get_setting(runtime.config.database,"automation_enabled")=="false"
    finally:
        catalogue.close()
        page.close()
        runtime.close()
