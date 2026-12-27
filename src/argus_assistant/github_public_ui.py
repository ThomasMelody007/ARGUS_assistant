from PySide6.QtCore import Qt,QTimer,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QLineEdit,QPushButton,QPlainTextEdit,QMessageBox
from .github_public import repository_name,PublicGitHubClient

class PublicGitHubDialog(QDialog):
    def __init__(self,runtime,parent=None,client=None):
        super().__init__(parent)
        self.runtime=runtime
        self.client=client or PublicGitHubClient()
        self.future=None
        self.snapshot=None
        self.setWindowTitle("Public GitHub repository")
        self.resize(550,370)
        layout=QVBoxLayout(self)
        self.status=QLabel("Read-only public GitHub metadata. No account token, clone, upload or repository changes.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.repo=QLineEdit()
        self.repo.setPlaceholderText("owner/repository or https://github.com/owner/repository")
        layout.addWidget(self.repo)
        self.fetch=QPushButton("Approve public repository lookup")
        self.fetch.clicked.connect(self.collect)
        layout.addWidget(self.fetch)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.open=QPushButton("Open repository on GitHub")
        self.open.setEnabled(False)
        self.open.clicked.connect(self.open_repo)
        layout.addWidget(self.open)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        try:name=repository_name(self.repo.text())
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        if QMessageBox.question(self,"Approve public GitHub lookup",f"Request public metadata for {name} from api.github.com? No credentials or local files are sent.")!=QMessageBox.StandardButton.Yes:return
        self.snapshot=None
        self.open.setEnabled(False)
        self.output.clear()
        self.fetch.setEnabled(False)
        self.repo.setEnabled(False)
        self.status.setText("Requesting public GitHub metadata…")
        self.future=self.runtime.tasks.submit(self.client.fetch,name,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            snapshot=self.future.result()
            self.snapshot=snapshot
            self.output.setPlainText("\n".join((
                snapshot.full_name,f"Default branch: {snapshot.branch}",f"Stars: {snapshot.stars:,}",
                f"Forks: {snapshot.forks:,}",f"Open issues and pull requests: {snapshot.open_items:,}",
                f"Archived: {'yes' if snapshot.archived else 'no'}",
                f"Last push (UTC): {snapshot.pushed_at or 'unavailable'}",f"Retrieved (UTC): {snapshot.retrieved_at}",
            )))
            self.status.setText("Public GitHub metadata snapshot (not a live connection).")
            self.open.setEnabled(True)
        except Exception:
            self.snapshot=None
            self.output.clear()
            self.status.setText("Public repository lookup unavailable; check name, visibility, network or GitHub rate limits.")
        self.future=None
        self.timer.stop()
        self.fetch.setEnabled(True)
        self.repo.setEnabled(True)

    def open_repo(self):
        if self.snapshot is not None and self.runtime.config.external_allowed():
            QDesktopServices.openUrl(QUrl("https://github.com/"+repository_name(self.snapshot.full_name)))

    def done(self,result):
        self.timer.stop()
        super().done(result)
