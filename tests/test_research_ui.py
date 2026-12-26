import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.research import Passage
from argus_assistant.research_ui import ResearchPage


def test_document_summary_reviewed_handoff(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    prompts=[]
    page=ResearchPage(runtime,prompts.append)
    try:
        page.passages=[Passage('example.txt','line 1','Original research text')]
        page.query.setText('research')
        monkeypatch.setattr(QMessageBox,'question',lambda *args:QMessageBox.StandardButton.No)
        page.summarise()
        assert prompts==[]
        monkeypatch.setattr(QMessageBox,'question',lambda *args:QMessageBox.StandardButton.Yes)
        page.summarise()
        assert len(prompts)==1
        assert 'example.txt · line 1' in prompts[0]
        assert 'Original research text' in prompts[0]
    finally:
        page.close()
        runtime.close()
