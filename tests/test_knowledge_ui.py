import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant import knowledge_ui
from argus_assistant.memory import MemoryStore
from argus_assistant.planner import Planner
from test_goals import Vault


def test_search_requires_selected_sources(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    vault=Vault()
    monkeypatch.setattr(knowledge_ui,'Credentials',lambda:vault)
    MemoryStore(tmp_path/'memory.db',vault).save('Private memory','Security topic')
    Planner(tmp_path/'planner.db',vault).add('note','Chosen note',notes='Security notes')
    page=knowledge_ui.KnowledgePage(runtime)
    try:
        page.query.setText('security')
        page.start()
        assert page.future is None
        page.sources['Personal notes'].setChecked(True)
        page.start()
        page.future.result(timeout=5)
        page.poll()
        assert 'Chosen note' in page.output.toPlainText()
        assert 'Private memory' not in page.output.toPlainText()
    finally:
        page.timer.stop()
        page.close()
        runtime.close()
