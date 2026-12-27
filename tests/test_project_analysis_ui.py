import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.project_analysis_ui import ProjectAnalysisDialog

def test_static_project_report(tmp_path):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/"app"))
    root=tmp_path/"project";root.mkdir()
    marker=tmp_path/"marker"
    (root/"good.py").write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n")
    (root/"bad.py").write_text("def broken(\n")
    (root/"pyproject.toml").write_text('[project]\nrequires-python = ">=3.11"\n')
    dialog=ProjectAnalysisDialog(runtime,root)
    try:
        dialog.future.result(timeout=5)
        dialog.poll()
        assert "Python files statically reviewed: 2" in dialog.report.toPlainText()
        assert "bad.py" in dialog.report.toPlainText()
        assert "Declared Python constraint: >=3.11" in dialog.report.toPlainText()
        assert not marker.exists()
    finally:
        dialog.close()
        runtime.close()

def test_approved_minimal_project_memory(tmp_path,monkeypatch):
    from PySide6.QtWidgets import QInputDialog,QMessageBox
    from argus_assistant.memory import MemoryStore
    from test_goals import Vault
    runtime=Runtime.start(Config(tmp_path/"app"))
    root=tmp_path/"project";root.mkdir()
    (root/"private_filename.py").write_text("def broken(\n")
    store=MemoryStore(tmp_path/"memory.db",Vault())
    dialog=ProjectAnalysisDialog(runtime,root,memory_store=store)
    try:
        dialog.future.result(timeout=5)
        dialog.poll()
        assert dialog.remember.isEnabled()
        assert "private_filename.py" in dialog.report.toPlainText()
        monkeypatch.setattr(QInputDialog,"getText",lambda *args:("Saved project",True))
        monkeypatch.setattr(QMessageBox,"exec",lambda self:QMessageBox.StandardButton.No)
        dialog.remember.click()
        assert not store.list()
        monkeypatch.setattr(QMessageBox,"exec",lambda self:QMessageBox.StandardButton.Yes)
        dialog.remember.click()
        records=store.list()
        assert len(records)==1 and records[0]["title"]=="Saved project"
        assert "private_filename" not in records[0]["content"]
        assert "issue count: 1" in records[0]["content"]
        assert not dialog.remember.isEnabled()
    finally:
        dialog.close()
        runtime.close()
