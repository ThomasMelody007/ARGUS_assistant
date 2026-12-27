import os,sys
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.test_runner_ui import ProjectTestsDialog
from argus_assistant.test_runner import TestResult

def test_project_runner_explicit_confirmation(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/"app"))
    root=tmp_path/"project";root.mkdir();(root/"tests").mkdir()
    calls=[]
    def run(*args,approved=False):
        calls.append((args,approved))
        return TestResult("completed",0,.1,"Ran 1 test")
    monkeypatch.setattr("argus_assistant.test_runner_ui.run_tests",run)
    dialog=ProjectTestsDialog(runtime,root.resolve())
    try:
        dialog.interpreter.setText(sys.executable)
        monkeypatch.setattr(QMessageBox,"exec",lambda self:QMessageBox.StandardButton.No)
        dialog.start()
        assert not calls and dialog.future is None
        monkeypatch.setattr(QMessageBox,"exec",lambda self:QMessageBox.StandardButton.Yes)
        dialog.start()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert calls and calls[0][1] is True
        assert "Ran 1 test" in dialog.output.toPlainText()
        assert "successfully" in dialog.status.text()
    finally:
        dialog.timer.stop()
        dialog.close()
        runtime.close()
