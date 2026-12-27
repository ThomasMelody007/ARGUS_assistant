import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from argus_assistant.routines_ui import RoutinesDialog
from argus_assistant.reminders_ui import RemindersPage
from argus_assistant.routines import Routines
from argus_assistant.runtime import Runtime
from argus_assistant.config import Config
from datetime import datetime,timezone,timedelta

class Vault:
    def __init__(self):self.keys={}
    def get(self,key):return self.keys.get(key)
    def store(self,key,value):self.keys[key]=value

def test_routine_dialog_and_in_app_scheduler(tmp_path):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/"app"))
    service=Routines(tmp_path/"routines.db",Vault())
    messages=[]
    dialog=RoutinesDialog(lambda:service)
    page=RemindersPage(runtime,lambda:None,messages.append,lambda:service)
    try:
        dialog.mode.setCurrentIndex(1)
        dialog.title.setText("Private daily routine")
        dialog.save()
        assert len(service.list())==1
        assert "Private daily routine" in dialog.rows.item(0).text()
        service.add_once("Private alarm",datetime.now(timezone.utc)-timedelta(minutes=1))
        assert not page.routines_enabled.isChecked()
        page.check_routines()
        assert page.routine_future is None
        page.routines_enabled.setChecked(True)
        page.check_routines()
        page.routine_future.result(timeout=5)
        page.check_routines()
        assert messages and "Private" not in messages[0]
        page.routine_ticks=15
        page.check_routines()
        page.routine_future.result(timeout=5)
        page.check_routines()
        assert len(messages)==1
    finally:
        page.timer.stop()
        dialog.close()
        page.close()
        runtime.close()

def test_routine_context_requires_selection_and_approval(tmp_path,monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    service=Routines(tmp_path/"routines.db",Vault())
    service.add_weekly("Private saved routine",10,15,[2])
    prompts=[]
    dialog=RoutinesDialog(lambda:service,context_callback=prompts.append)
    try:
        dialog.prepare.click()
        assert not prompts
        dialog.rows.setCurrentRow(0)
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.No)
        dialog.prepare.click()
        assert not prompts
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        dialog.prepare.click()
        assert "Wednesday" in prompts[0] and "10:15" in prompts[0]
        assert "last_fired" not in prompts[0]
        assert len(service.list())==1
    finally:
        dialog.close()
