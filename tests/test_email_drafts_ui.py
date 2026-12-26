import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.email_drafts import EmailDrafts
from argus_assistant.email_drafts_ui import EmailDraftPage
from test_goals import Vault


def test_email_draft_local_handoff(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    drafts=EmailDrafts(tmp_path/'email-drafts.db',Vault())
    prompts=[]
    page=EmailDraftPage(None,prompts.append,drafts)
    try:
        page.recipient.setText('person@example.test')
        page.subject.setText('Meeting')
        page.body.setPlainText('Can we meet?')
        page.save()
        page.rows.setCurrentRow(0)
        assert page.body.toPlainText()=='Can we meet?'
        page.purpose.setText('Make polite')
        monkeypatch.setattr(QMessageBox,'question',lambda *a:QMessageBox.StandardButton.No)
        page.prepare()
        assert prompts==[]
        monkeypatch.setattr(QMessageBox,'question',lambda *a:QMessageBox.StandardButton.Yes)
        page.prepare()
        assert 'Can we meet?' in prompts[0]
        assert 'person@example.test' not in prompts[0]
        page.remove()
        assert drafts.list()==[]
    finally:
        page.close()
