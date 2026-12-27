from PySide6.QtCore import Qt,QTimer,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QLineEdit,QPushButton,QPlainTextEdit,QMessageBox
from .github_public import repository_name,PublicGitHubClient,AuthorizedGitHubClient
from .security import Credentials

class PublicGitHubDialog(QDialog):
    KEY="github-fine-grained-pat"

    def __init__(self,runtime,parent=None,client=None,authenticated=False):
        super().__init__(parent)
        self.runtime=runtime
        self.authenticated=authenticated
        self.client=client if authenticated else (client or PublicGitHubClient())
        self.future=None
        self.snapshot=None
        self.setWindowTitle("Authorized GitHub repository" if authenticated else "Public GitHub repository")
        self.resize(550,370)
        layout=QVBoxLayout(self)
        self.status=QLabel("Read-only authorized GitHub metadata. Create a fine-grained token limited to the selected repositories and Metadata read permission. No clone, upload or repository changes." if authenticated else "Read-only public GitHub metadata. No account token, clone, upload or repository changes.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        if authenticated:
            self.token=QLineEdit()
            self.token.setEchoMode(QLineEdit.EchoMode.Password)
            self.token.setPlaceholderText("Fine-grained GitHub personal access token")
            layout.addWidget(self.token)
            self.save_token=QPushButton("Save token in Windows Credential Manager")
            self.save_token.clicked.connect(self.store_token)
            layout.addWidget(self.save_token)
            self.remove_token=QPushButton("Remove saved GitHub token")
            self.remove_token.clicked.connect(self.delete_token)
            layout.addWidget(self.remove_token)
        self.repo=QLineEdit()
        self.repo.setPlaceholderText("owner/repository or https://github.com/owner/repository")
        layout.addWidget(self.repo)
        self.fetch=QPushButton("Approve authorized repository lookup" if authenticated else "Approve public repository lookup")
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

    def store_token(self):
        if not self.authenticated or self.future is not None:return
        token=self.token.text().strip()
        try:AuthorizedGitHubClient(token)
        except ValueError:
            self.status.setText("Enter a valid fine-grained GitHub personal access token.")
            return
        if QMessageBox.question(self,"Save GitHub token","Store this fine-grained token in Windows Credential Manager, replacing any previously saved GitHub token? No network request will be made.")!=QMessageBox.StandardButton.Yes:return
        try:
            Credentials().store(self.KEY,token)
            self.token.clear()
            self.status.setText("Token saved securely. Access has not yet been verified.")
        except Exception:
            self.status.setText("Could not save token securely. No plaintext fallback.")

    def delete_token(self):
        if not self.authenticated or self.future is not None:return
        if QMessageBox.question(self,"Remove GitHub token","Remove the saved local GitHub token? Revoke it on GitHub separately if needed.")!=QMessageBox.StandardButton.Yes:return
        try:
            vault=Credentials()
            if vault.get(self.KEY):vault.delete(self.KEY)
            self.token.clear()
            self.snapshot=None
            self.output.clear()
            self.open.setEnabled(False)
            self.status.setText("Saved local GitHub token removed.")
        except Exception:
            self.status.setText("Could not access Windows Credential Manager.")

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        try:name=repository_name(self.repo.text())
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        detail=(f"Request metadata for {name} from api.github.com using your saved fine-grained token? No local files are sent." if self.authenticated else f"Request public metadata for {name} from api.github.com? No credentials or local files are sent.")
        if QMessageBox.question(self,"Approve GitHub lookup",detail)!=QMessageBox.StandardButton.Yes:return
        try:
            client=self.client or AuthorizedGitHubClient(Credentials().get(self.KEY))
        except Exception:
            self.status.setText("Save a valid fine-grained token in Windows Credential Manager first.")
            return
        self.snapshot=None
        self.open.setEnabled(False)
        self.output.clear()
        self.fetch.setEnabled(False)
        self.repo.setEnabled(False)
        self.status.setText("Requesting public GitHub metadata…")
        self.future=self.runtime.tasks.submit(client.fetch,name,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            snapshot=self.future.result()
            self.snapshot=snapshot
            self.output.setPlainText("\n".join((
                snapshot.full_name,f"Default branch: {snapshot.branch}",f"Stars: {snapshot.stars:,}",
                f"Forks: {snapshot.forks:,}",f"Open issues and pull requests: {snapshot.open_items:,}",
                f"Archived: {'yes' if snapshot.archived else 'no'}",f"Visibility: {'private' if snapshot.private else 'public'}",
                f"Last push (UTC): {snapshot.pushed_at or 'unavailable'}",f"Retrieved (UTC): {snapshot.retrieved_at}",
            )))
            self.status.setText("Authorized GitHub metadata snapshot (not a continuous connection)." if self.authenticated else "Public GitHub metadata snapshot (not a live connection).")
            self.open.setEnabled(True)
        except Exception:
            self.snapshot=None
            self.output.clear()
            self.status.setText("Repository lookup unavailable; check name, token permissions if applicable, network or GitHub rate limits.")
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
