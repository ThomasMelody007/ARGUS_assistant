import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.file_management import copy_file,rename_file
from argus_assistant.file_management_ui import FileManagementPage


def test_file_action_confirmation_and_copy(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/'app'))
    page=FileManagementPage(runtime)
    source=tmp_path/'source.txt';source.write_text('Original data')
    destination=tmp_path/'dest';destination.mkdir()
    try:
        monkeypatch.setattr(QMessageBox,'exec',lambda self:QMessageBox.StandardButton.No)
        page.confirm_and_start('Copy','Test',copy_file,source.resolve(),destination.resolve())
        assert page.future is None
        assert not (destination/source.name).exists()
        monkeypatch.setattr(QMessageBox,'exec',lambda self:QMessageBox.StandardButton.Yes)
        page.confirm_and_start('Copy','Test',copy_file,source.resolve(),destination.resolve())
        assert page.future is not None
        page.future.result(timeout=5)
        page.poll()
        assert (destination/source.name).read_text()=='Original data'
        assert source.exists()
        assert page.future is None
    finally:
        page.timer.stop()
        page.close()
        runtime.close()


def test_rename_confirmation_and_controls(tmp_path,monkeypatch):
    if os.name!="nt":
        return
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/'app'))
    page=FileManagementPage(runtime)
    source=tmp_path/'original.txt';source.write_text('Original data')
    try:
        monkeypatch.setattr(QMessageBox,'exec',lambda self:QMessageBox.StandardButton.No)
        page.confirm_and_start('Rename','Test',rename_file,source.resolve(),'new.txt')
        assert source.exists() and page.future is None
        monkeypatch.setattr(QMessageBox,'exec',lambda self:QMessageBox.StandardButton.Yes)
        page.confirm_and_start('Rename','Test',rename_file,source.resolve(),'new.txt')
        assert not page.move.isEnabled() and not page.rename.isEnabled()
        page.future.result(timeout=5)
        page.poll()
        assert not source.exists()
        assert (tmp_path/'new.txt').read_text()=='Original data'
        assert page.move.isEnabled() and page.rename.isEnabled()
    finally:
        page.timer.stop()
        page.close()
        runtime.close()
