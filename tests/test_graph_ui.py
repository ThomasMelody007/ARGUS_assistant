from datetime import datetime,timezone,timedelta
from PySide6.QtWidgets import QMessageBox
from argus_assistant.graph_read import GraphPreview
from argus_assistant.graph_ui import GraphPage
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime


def test_graph_metadata_draft_requires_approval_and_freshness(tmp_path,monkeypatch):
    runtime=Runtime.start(Config(tmp_path))
    previews={}
    drafts=[]
    page=GraphPage(runtime,'unread mail',previews,lambda text:drafts.append(text))
    now=datetime.now(timezone.utc)
    previews['unread mail']=GraphPreview('unread mail',now.isoformat(),('Sender · Subject',),False)
    try:
        monkeypatch.setattr(QMessageBox,'question',lambda *args:QMessageBox.StandardButton.No)
        page.handoff()
        assert drafts==[]
        monkeypatch.setattr(QMessageBox,'question',lambda *args:QMessageBox.StandardButton.Yes)
        page.handoff()
        assert len(drafts)==1 and 'Sender · Subject' in drafts[0]
        previews['unread mail']=GraphPreview('unread mail',(now-timedelta(minutes=16)).isoformat(),('Old',),False)
        page.handoff()
        assert len(drafts)==1
        page.clear()
        page.handoff()
        assert len(drafts)==1 and not previews and not page.handoff_button.isEnabled()
    finally:
        page.close()
        runtime.close()
