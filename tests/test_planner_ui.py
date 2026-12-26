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
