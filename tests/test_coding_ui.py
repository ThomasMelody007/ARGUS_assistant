import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication,QFileDialog
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.coding_ui import CodingPage


def test_selected_python_analysis_without_execution(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/'app'))
    root=tmp_path/'project';root.mkdir()
    marker=tmp_path/'not-created'
    (root/'example.py').write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n")
    (root/'token.py').write_text('not shown')
    page=CodingPage(runtime,lambda prompt:None)
    try:
        monkeypatch.setattr(QFileDialog,'getExistingDirectory',lambda *args:str(root))
        page.select_project()
        page.future.result(timeout=5)
        page.poll()
        assert page.files.count()==1
        page.files.setCurrentRow(0)
        assert page.syntax.isEnabled()
        page.check_syntax()
        assert 'syntax check passed' in page.info.text()
        assert not marker.exists()
    finally:
        page.timer.stop()
        page.close()
        runtime.close()
