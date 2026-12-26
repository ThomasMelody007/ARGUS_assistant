import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from argus_assistant.goals import Goals
from argus_assistant.goals_ui import GoalsPage
from test_goals import Vault


def test_goals_page(tmp_path):
    app = QApplication.instance() or QApplication([])
    goals = Goals(tmp_path / "goals.db", Vault())
    page = GoalsPage(None, goals)
    try:
        page.title.setText("Course goal")
        page.progress.setValue(25)
        page.save()
        assert page.rows.count() == 1
        page.rows.setCurrentRow(0)
        page.progress.setValue(100)
        page.save()
        assert goals.list()[0]["status"] == "Complete"
        assert page.rows.count() == 1
    finally:
        page.close()
