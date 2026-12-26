import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.briefing_history_ui import BriefingHistoryPage
from argus_assistant.briefing_history import BriefingHistory
from test_briefing_history import Vault


def test_history_requires_explicit_approval(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    history=BriefingHistory(tmp_path/'briefing.db',Vault())
    page=BriefingHistoryPage(None,lambda:'Private report',history)
    try:
        monkeypatch.setattr(QMessageBox,'question',lambda *args:QMessageBox.StandardButton.No)
        page.save()
        assert history.list()==[]
        monkeypatch.setattr(QMessageBox,'question',lambda *args:QMessageBox.StandardButton.Yes)
        page.save()
        page.rows.setCurrentRow(0)
        assert page.text.toPlainText()=='Private report'
        page.remove()
        assert history.list()==[]
    finally:
        page.close()
