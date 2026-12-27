from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QPlainTextEdit,QPushButton
from .project_analysis import analyze_project,format_analysis
from .project_environment import environment_report

def combined_report(root):
    result=format_analysis(analyze_project(root))
    try:environment=environment_report(root)
    except (OSError,ValueError):environment="Development environment snapshot unavailable."
    return result+"\n\n"+environment


class ProjectAnalysisDialog(QDialog):
    def __init__(self,runtime,root,parent=None):
        super().__init__(parent)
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
            self.report.setPlainText(self.future.result())
            self.status.setText("Static analysis complete (bounded snapshot).")
        except Exception:
            self.status.setText("Project analysis unavailable. Check folder permissions.")
        self.future=None
        self.timer.stop()

    def done(self,result):
        self.timer.stop()
        super().done(result)

    def closeEvent(self,event):
        self.timer.stop()
        super().closeEvent(event)
