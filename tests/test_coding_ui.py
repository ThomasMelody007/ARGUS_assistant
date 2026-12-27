import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication,QFileDialog,QInputDialog,QMessageBox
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

def test_create_project_with_confirmation(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/'app'))
    parent=tmp_path/'projects';parent.mkdir()
    page=CodingPage(runtime,lambda prompt:None)
    try:
        monkeypatch.setattr(QFileDialog,'getExistingDirectory',lambda *args:str(parent))
        monkeypatch.setattr(QInputDialog,'getText',lambda *args:("TestProject",True))
        monkeypatch.setattr(QMessageBox,'exec',lambda self:QMessageBox.StandardButton.No)
        page.create_project()
        assert not (parent/'TestProject').exists()
        assert page.future is None
        monkeypatch.setattr(QMessageBox,'exec',lambda self:QMessageBox.StandardButton.Yes)
        page.create_project()
        page.future.result(timeout=5)
        page.poll()
        assert (parent/'TestProject'/'tests'/'test_app.py').is_file()
        assert page.files.count()==3
        assert page.tests.isEnabled()
        assert page.create.isEnabled()
    finally:
        page.timer.stop()
        page.close()
        runtime.close()

def test_coding_task_draft_handoff(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/'app'))
    root=tmp_path/'project';root.mkdir()
    (root/'example.py').write_text("print('hello')")
    prompts=[]
    page=CodingPage(runtime,prompts.append)
    try:
        monkeypatch.setattr(QInputDialog,'getMultiLineText',lambda *args:("A standard library CLI",True))
        page.prepare_generation()
        assert "A standard library CLI" in prompts[0]
        page.inspect_project(str(root))
        page.future.result(timeout=5)
        page.poll()
        page.files.setCurrentRow(0)
        page.task.setCurrentText("Explain selected code")
        page.prepare_review()
        assert "Explain the selected source" in prompts[1]
        assert "print('hello')" in prompts[1]
        assert "Nothing was sent" in page.info.text()
        monkeypatch.setattr(QInputDialog,'getMultiLineText',lambda *args:("",False))
        page.prepare_review()
        assert len(prompts)==2
    finally:
        page.timer.stop()
        page.close()
        runtime.close()
