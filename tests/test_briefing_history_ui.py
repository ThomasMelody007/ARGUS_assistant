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

def test_real_local_research_evidence_history(tmp_path,monkeypatch):
    from argus_assistant.research import extract,evidence_report
    app=QApplication.instance() or QApplication([])
    source=tmp_path/"evidence.txt"
    source.write_text("Synthetic source evidence")
    report=evidence_report(extract(source),"evidence")
    vault=Vault()
    history=BriefingHistory(tmp_path/"research.db",vault,kind="research")
    page=BriefingHistoryPage(None,lambda:report,history,kind="research")
    try:
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.No)
        page.save()
        assert not history.list()
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        page.save()
        page.rows.setCurrentRow(0)
        assert "Synthetic source evidence" in page.text.toPlainText()
        assert "evidence.txt" in page.text.toPlainText()
        assert "research-encryption-key" in vault.keys
        assert "briefing-encryption-key" not in vault.keys
        assert b"Synthetic source evidence" not in (tmp_path/"research.db").read_bytes()
        page.remove()
        assert not history.list()
    finally:
        page.close()
