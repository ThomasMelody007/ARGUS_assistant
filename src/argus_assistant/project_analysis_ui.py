from datetime import datetime,timezone
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QPlainTextEdit,QPushButton,QInputDialog,QMessageBox
from .project_analysis import analyze_project,format_analysis,memory_summary
from .project_environment import environment_report

def combined_report(root):
    analysis=analyze_project(root)
    captured=datetime.now(timezone.utc)
    result=format_analysis(analysis)
    try:environment=environment_report(root)
    except (OSError,ValueError):environment="Development environment snapshot unavailable."
    return result+"\n\n"+environment,memory_summary(analysis,captured)


class ProjectAnalysisDialog(QDialog):
    def __init__(self,runtime,root,parent=None,memory_store=None):
        super().__init__(parent)
        self.runtime=runtime
        self.memory_store=memory_store
        self.summary=None
        self.setWindowTitle("Static project overview")
        self.resize(660,480)
        layout=QVBoxLayout(self)
        self.status=QLabel("Read-only source scan in progress. No files are executed or changed.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.report=QPlainTextEdit()
        self.report.setReadOnly(True)
        self.report.setAccessibleName("Static project analysis")
        layout.addWidget(self.report,1)
        self.remember=QPushButton("Save minimal snapshot to encrypted memory")
        self.remember.setEnabled(False)
        self.remember.clicked.connect(self.save_memory)
        layout.addWidget(self.remember)
        close=QPushButton("Close")
        close.clicked.connect(self.reject)
        layout.addWidget(close)
        self.future=runtime.tasks.submit(combined_report,root)
        self.timer=QTimer(self)
        self.timer.setInterval(150)
        self.timer.timeout.connect(self.poll)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            report,self.summary=self.future.result()
            self.report.setPlainText(report)
            self.remember.setEnabled(True)
            self.status.setText("Static analysis complete (bounded snapshot).")
        except Exception:
            self.status.setText("Project analysis unavailable. Check folder permissions.")
        self.future=None
        self.timer.stop()


    def save_memory(self):
        if self.summary is None:return
        name,ok=QInputDialog.getText(self,"Name saved project","Project memory label (do not include private paths):")
        if not ok or not name.strip():return
        if len(name.strip())>200:
            self.status.setText("Enter a project label of up to 200 characters.")
            return
        box=QMessageBox(self)
        box.setWindowTitle("Approve encrypted project memory")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(f"Save this snapshot under {name.strip()}? No automatic model upload.\n\n{self.summary}")
        box.setStandardButtons(QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        if box.exec()!=QMessageBox.StandardButton.Yes:return
        try:
            if self.memory_store is None:
                from .memory import MemoryStore
                from .security import Credentials
                self.memory_store=MemoryStore(self.runtime.config.root/"memory.db",Credentials())
            self.memory_store.save(name,self.summary,"Project snapshot")
            self.remember.setEnabled(False)
            self.status.setText("Minimal project snapshot saved in encrypted Memory.")
        except Exception:
            self.status.setText("Could not save project memory securely.")

    def done(self,result):
        self.timer.stop()
        super().done(result)

    def closeEvent(self,event):
        self.timer.stop()
        super().closeEvent(event)
