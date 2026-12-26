import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication,QFileDialog,QInputDialog,QMessageBox
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.backup import create_backup
from argus_assistant.backup_ui import BackupPage
from argus_assistant.storage import get_setting,set_setting


def test_approved_recovery_extraction(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/'app'))
    set_setting(runtime.config.database,'theme','dark')
    backup=tmp_path/'recovery.zip'
    create_backup(runtime.config.root,backup)
    page=BackupPage(runtime)
    try:
        monkeypatch.setattr(QFileDialog,'getOpenFileName',lambda *a:(str(backup),''))
        monkeypatch.setattr(QFileDialog,'getExistingDirectory',lambda *a:str(tmp_path.resolve()))
        monkeypatch.setattr(QInputDialog,'getText',lambda *a:('recovered',True))
        monkeypatch.setattr(QMessageBox,'question',lambda *a:QMessageBox.StandardButton.No)
        page.restore()
        assert page.future is None
        assert not (tmp_path/'recovered').exists()
        monkeypatch.setattr(QMessageBox,'question',lambda *a:QMessageBox.StandardButton.Yes)
        page.restore()
        assert page.future is not None
        assert page.future.result(timeout=5)==1
        page.poll()
        assert get_setting(tmp_path/'recovered'/'settings.db','theme')=='dark'
        assert get_setting(runtime.config.database,'theme')=='dark'
        assert 'Active workspace unchanged' in page.info.text()
    finally:
        page.timer.stop()
        page.close()
        runtime.close()
