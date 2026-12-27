from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QFileDialog,QPlainTextEdit
from .git_status import git_status,git_history

class GitStatusPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.future=None
        self.workspace_locked=False
        self.discard=False
        self.root=None
        self.reading_history=False
        layout=QVBoxLayout(self)
        self.status=QLabel("Inspect an approved local Git repository. Shows branch and tracked changes only; no commands modifying or uploading files.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.choose=QPushButton("Choose repository root")
        self.choose.clicked.connect(self.select)
        layout.addWidget(self.choose)
        self.refresh=QPushButton("Read Git status")
        self.refresh.clicked.connect(self.start)
        self.refresh.setEnabled(False)
        layout.addWidget(self.refresh)
        self.history=QPushButton("Read recent local commits")
        self.history.clicked.connect(self.start_history)
        self.history.setEnabled(False)
        layout.addWidget(self.history)
        public=QPushButton("Inspect public GitHub repository")
        public.clicked.connect(self.open_public)
        layout.addWidget(public)
        authorized=QPushButton("Inspect authorized GitHub repository")
        authorized.clicked.connect(self.open_authorized)
        layout.addWidget(authorized)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def set_workspace_locked(self,locked):
        self.workspace_locked=locked
        if locked:
            self.discard=True
            self.root=None
            self.output.clear()
            if self.future is not None:self.future.cancel()
            self.status.setText("Local Git preview cleared for privacy lock.")
        self.choose.setEnabled(not locked and self.future is None)
        self.refresh.setEnabled(not locked and self.future is None and self.root is not None)
        self.history.setEnabled(not locked and self.future is None and self.root is not None)

    def open_authorized(self):
        if self.workspace_locked:return
        from .github_public_ui import PublicGitHubDialog
        dialog=PublicGitHubDialog(self.runtime,self,authenticated=True)
        dialog.exec()
        dialog.deleteLater()

    def open_public(self):
        if self.workspace_locked:return
        from .github_public_ui import PublicGitHubDialog
        dialog=PublicGitHubDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def select(self):
        if self.workspace_locked or self.future is not None:return
        path=QFileDialog.getExistingDirectory(self,"Select local Git repository")
        if path and not self.workspace_locked:
            self.root=path
            self.status.setText(f"Selected repository: {path}")
            self.output.clear()
            self.refresh.setEnabled(True)
            self.history.setEnabled(True)

    def start_history(self):
        self._start(True)

    def start(self):
        self._start(False)

    def _start(self,history):
        if self.workspace_locked or not self.root or self.future is not None:
            return
        self.discard=False
        self.choose.setEnabled(False)
        self.refresh.setEnabled(False)
        self.history.setEnabled(False)
        self.reading_history=history
        self.output.clear()
        self.future=self.runtime.tasks.submit(git_history if history else git_status,self.root,True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():
            return
        try:
            if self.discard or self.workspace_locked:
                self.status.setText("Pending Git preview discarded.")
            else:
                self.output.setPlainText(self.future.result())
                self.status.setText("Read-only recent local commits · maximum 30 · no remote connections." if self.reading_history else "Read-only tracked Git status · no remote connections.")
        except Exception:
            self.status.setText("Git inspection unavailable. Check that Git is installed and select an ordinary local repository root with the requested data.")
        self.future=None
        self.timer.stop()
        self.choose.setEnabled(not self.workspace_locked)
        self.refresh.setEnabled(not self.workspace_locked and self.root is not None)
        self.history.setEnabled(not self.workspace_locked and self.root is not None)
