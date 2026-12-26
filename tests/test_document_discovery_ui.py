import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication,QFileDialog
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.document_discovery_ui import DocumentDiscoveryPage


def test_discover_selected_folder(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/'app'))
    folder=tmp_path/'docs';folder.mkdir()
    (folder/'sample.txt').write_text('Contents not displayed')
    (folder/'excluded.exe').write_text('Not supported')
    page=DocumentDiscoveryPage(runtime)
    try:
        monkeypatch.setattr(QFileDialog,'getExistingDirectory',lambda *args:str(folder))
        page.start()
        page.future.result(timeout=5)
        page.poll()
        assert 'sample.txt' in page.output.toPlainText()
        assert 'Contents not displayed' not in page.output.toPlainText()
        assert 'excluded.exe' not in page.output.toPlainText()
    finally:
        page.timer.stop()
        page.close()
        runtime.close()
