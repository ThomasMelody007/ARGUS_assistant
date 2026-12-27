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

def test_selected_goal_handoff_requires_consent_and_omits_unsaved_form(tmp_path,monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    goals=Goals(tmp_path/"goals.db",Vault())
    goals.save("Saved goal",notes="PRIVATE NOTES",progress=25)
    prompts=[]
    page=GoalsPage(None,goals,context_callback=prompts.append)
    try:
        page.refresh()
        page.rows.setCurrentRow(0)
        page.progress.setValue(99)
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.No)
        page.prepare.click()
        assert not prompts
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        page.prepare.click()
        assert "Saved goal" in prompts[0]
        assert '"recorded_progress_percent": 25' in prompts[0]
        assert "PRIVATE NOTES" not in prompts[0]
        assert goals.list()[0]["progress"]==25
    finally:
        page.close()
