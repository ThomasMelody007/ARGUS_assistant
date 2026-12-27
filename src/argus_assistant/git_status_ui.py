from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QFileDialog,QPlainTextEdit
from .git_status import git_status

class GitStatusPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.future=None
        self.root=None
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

    def open_authorized(self):
        from .github_public_ui import PublicGitHubDialog
        dialog=PublicGitHubDialog(self.runtime,self,authenticated=True)
        dialog.exec()
        dialog.deleteLater()

    def open_public(self):
        from .github_public_ui import PublicGitHubDialog
        dialog=PublicGitHubDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def select(self):
        path=QFileDialog.getExistingDirectory(self,"Select local Git repository")
        if path:
            self.root=path
            self.status.setText(f"Selected repository: {path}")
            self.output.clear()
            self.refresh.setEnabled(True)

    def start(self):
        if not self.root or self.future is not None:
            return
        self.choose.setEnabled(False)
        self.refresh.setEnabled(False)
        self.future=self.runtime.tasks.submit(git_status,self.root,True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():
            return
        try:
            self.output.setPlainText(self.future.result())
            self.status.setText("Read-only tracked Git status · no remote connections.")
        except Exception:
            self.status.setText("Git status unavailable. Check that Git is installed and select an ordinary local repository root.")
        self.future=None
        self.timer.stop()
        self.choose.setEnabled(True)
        self.refresh.setEnabled(True)
