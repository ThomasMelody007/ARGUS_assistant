from PySide6.QtCore import QTimer
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QLineEdit,QPlainTextEdit,QPushButton,QTextBrowser,QMessageBox
from .cloud_ui import CloudPage
from .security import Credentials
from .web_research import PublicResearch

class WebResearchPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.future=None
        self.discard=False
        self.workspace_locked=False
        layout=QVBoxLayout(self)
        self.status=QLabel("Optional public web research. Save your OpenAI key in AI Chat and enable external providers. Only the typed query is sent; usage charges may apply.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.model=QLineEdit()
        self.model.setPlaceholderText("Supported web-search model ID")
        layout.addWidget(self.model)
        self.query=QPlainTextEdit()
        self.query.setPlaceholderText("Enter a public research question (no private records).")
        self.query.setMaximumHeight(100)
        layout.addWidget(self.query)
        self.run=QPushButton("Approve and search public web")
        self.run.clicked.connect(self.start)
        layout.addWidget(self.run)
        self.cancel=QPushButton("Discard pending result")
        self.cancel.setEnabled(False)
        self.cancel.clicked.connect(self.stop)
        layout.addWidget(self.cancel)
        self.output=QTextBrowser()
        self.output.setOpenLinks(False)
        self.output.setOpenExternalLinks(False)
        self.output.anchorClicked.connect(self.open_source)
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.poll)

    def set_workspace_locked(self,locked):
        self.workspace_locked=locked
        if locked:
            self.discard=True
            self.query.clear()
            self.output.clear()
            if self.future is not None:self.future.cancel()
            self.status.setText("Research preview cleared. Sent requests may still complete or incur charges.")
        self.run.setEnabled(not locked and self.future is None)

    def open_source(self,url):
        if not self.workspace_locked and self.runtime.config.external_allowed() and url.scheme()=="https":
            QDesktopServices.openUrl(url)

    def start(self):
        if self.workspace_locked or self.future is not None:
            return
        if not self.runtime.config.external_allowed():
            self.status.setText("External provider requests are disabled in Settings.")
            return
        query=self.query.toPlainText().strip()
        if not 1<=len(query)<=2000:
            self.status.setText("Enter a public query of 1–2,000 characters.")
            return
        try:
            provider=PublicResearch(Credentials().get(CloudPage.KEY),self.model.text().strip(),timeout=90)
        except Exception:
            self.status.setText("Save a valid API key and enter a supported model ID first.")
            return
        if QMessageBox.question(self,"Approve public internet research","Send only this public query to OpenAI and allow web search? Model and search charges may apply.")!=QMessageBox.StandardButton.Yes:
            return
        if self.workspace_locked or not self.runtime.config.external_allowed():return
        self.discard=False
        self.output.clear()
        self.run.setEnabled(False)
        self.cancel.setEnabled(True)
        self.status.setText("Research request running…")
        self.future=self.runtime.tasks.submit(provider.search,query,True)
        self.timer.start()

    def stop(self):
        self.discard=True
        self.status.setText("Pending result will be discarded. Request already sent may still finish or incur charges.")

    def poll(self):
        if self.future is None or not self.future.done():
            return
        try:
            result=self.future.result()
            if not self.discard and not self.workspace_locked:
                self.output.setHtml(result.html_body)
                self.status.setText(f"{result.citations} source citation(s) · retrieved {result.retrieved_at}. Review linked sources.")
            else:
                self.status.setText("Result discarded.")
        except Exception:
            self.status.setText("Result discarded." if self.discard else "Research unavailable or no valid cited output. Check key, model and provider.")
        self.future=None
        self.timer.stop()
        self.run.setEnabled(not self.workspace_locked)
        self.cancel.setEnabled(False)
