import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from argus_assistant.planner_ui import PlannerPage
from argus_assistant.planner import Planner

class Vault:
    def __init__(self):
        self.data = {}
    def get(self, key):
        return self.data.get(key)
    def store(self, key, value):
        self.data[key] = value

def test_task_page(tmp_path):
    app = QApplication.instance() or QApplication([])
    planner = Planner(tmp_path / "planner.db", Vault())
    page = PlannerPage(None, "task", planner)
    try:
        page.title.setText("Test task")
        page.add()
        assert page.items.count() == 1
        page.items.setCurrentRow(0)
        page.toggle()
        assert planner.list("task")[0]["done"]
    finally:
        page.close()


def test_assignment_page(tmp_path):
    app = QApplication.instance() or QApplication([])
    planner = Planner(tmp_path / "planner.db", Vault())
    page = PlannerPage(None, "assignment", planner)
    try:
        page.title.setText("Coursework")
        page.module.setText("Digital Forensics")
        page.add()
        assert page.items.count() == 1
        assert "Digital Forensics" in page.items.item(0).text()
        page.items.setCurrentRow(0)
        page.toggle()
        assert planner.list("assignment")[0]["done"]
    finally:
        page.close()

def test_selected_calendar_context_requires_consent(tmp_path,monkeypatch):
    from datetime import datetime,timezone
    from PySide6.QtWidgets import QMessageBox
    planner=Planner(tmp_path/"planner.db",Vault())
    planner.add("event","Appointment",datetime(2027,1,4,15,tzinfo=timezone.utc),"PRIVATE NOTES")
    prompts=[]
    page=PlannerPage(None,"event",planner,context_callback=prompts.append)
    try:
        page.refresh()
        page.items.setCurrentRow(0)
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.No)
        page.prepare.click()
        assert not prompts
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        page.prepare.click()
        assert "Appointment" in prompts[0]
        assert "2027-01-04T15:00:00+00:00" in prompts[0]
        assert "PRIVATE NOTES" not in prompts[0]
    finally:
        page.close()

def test_manual_all_day_calendar_entry(tmp_path):
    from PySide6.QtCore import QDate
    planner=Planner(tmp_path/"planner.db",Vault())
    page=PlannerPage(None,"event",planner)
    try:
        page.title.setText("All-day event")
        page.all_day.setChecked(True)
        page.when.setDate(QDate(2027,1,4))
        page.add()
        row=planner.list("event")[0]
        assert row["when"] is None
        assert row["all_day_start"]=="2027-01-04"
        assert row["all_day_end"]=="2027-01-05"
        assert "All day" in page.items.item(0).text()
    finally:
        page.close()
