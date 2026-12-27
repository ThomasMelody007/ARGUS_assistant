from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QLineEdit,QPushButton,QPlainTextEdit,QMessageBox
from .graph_read import GraphClient,graph_summary_prompt

class GraphPage(QWidget):
    def __init__(self,runtime,kind,previews,local_chat=None):
        super().__init__()
        self.runtime=runtime
        self.kind=kind
        self.previews=previews
        self.local_chat=local_chat
        self.future=None
        layout=QVBoxLayout(self)
        self.status=QLabel("Microsoft Graph read-only preview. A short-lived delegated access token is required. No token or returned data is saved.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.token=QLineEdit()
        self.token.setMaxLength(16000)
        self.token.setEchoMode(QLineEdit.EchoMode.Password)
        self.token.setPlaceholderText("Paste delegated access token (not account password)")
        layout.addWidget(self.token)
        scope="Mail.ReadBasic" if kind=="unread mail" else "Calendars.ReadBasic"
        help_label=QLabel(f"Use only {scope} permission for this preview. See docs/microsoft-graph.md for setup. No body, attachment, writes or automatic paging.")
        help_label.setWordWrap(True)
        layout.addWidget(help_label)
        self.fetch=QPushButton("Approve read-only "+kind+" lookup")
        self.fetch.clicked.connect(self.collect)
        layout.addWidget(self.fetch)
        clear=QPushButton("Clear preview and token")
        clear.clicked.connect(self.clear)
        layout.addWidget(clear)
        self.handoff_button=QPushButton("Prepare local AI metadata summary draft")
        self.handoff_button.setEnabled(False)
        self.handoff_button.clicked.connect(self.handoff)
        if local_chat is not None:layout.addWidget(self.handoff_button)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)
        self.discard=False

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        token=self.token.text().strip()
        if not token:
            self.status.setText("Enter an authorized short-lived token first.")
            return
        if QMessageBox.question(self,"Approve Microsoft Graph lookup",
            f"Send this access token only to graph.microsoft.com and request a bounded read-only {self.kind} preview? Nothing will be modified or retained after this session.",
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        if not self.runtime.config.external_allowed():return
        self.clear()
        self.discard=False
        self.fetch.setEnabled(False)
        self.status.setText("Requesting one metadata page…")
        self.future=self.runtime.tasks.submit(GraphClient().fetch,self.kind,token,True)
        self.timer.start()

    def clear(self):
        self.discard=True
        self.token.clear()
        self.output.clear()
        self.previews.pop(self.kind,None)
        self.handoff_button.setEnabled(False)
        self.status.setText("Preview cleared. No local credentials retained.")

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            preview=self.future.result()
            if not self.discard and self.runtime.config.external_allowed():
                self.previews[self.kind]=preview
                self.output.setPlainText(preview.summary())
                self.status.setText("In-memory preview · not continuously synced")
                self.handoff_button.setEnabled(bool(preview.rows) and self.local_chat is not None)
        except Exception:
            if not self.discard:self.status.setText("Graph preview unavailable. Check token expiry, permissions, network and account support.")
        self.future=None
        self.timer.stop()
        self.fetch.setEnabled(True)

    def handoff(self):
        if self.local_chat is None:return
        preview=self.previews.get(self.kind)
        if preview is None or not preview.rows:
            self.status.setText("No metadata preview available.")
            self.handoff_button.setEnabled(False)
            return
        if QMessageBox.question(self,"Approve local metadata draft",
            "Copy the displayed metadata (including visible names and subjects) into an editable local AI draft? No message bodies or tokens are included. Review and redact before sending.",
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        if preview is not self.previews.get(self.kind):return
        try:prompt=graph_summary_prompt(preview,approved=True)
        except ValueError:
            self.status.setText("Preview expired or changed. Approve a fresh read.")
            self.handoff_button.setEnabled(False)
            return
        if self.local_chat(prompt) is False:
            self.status.setText("Local AI did not accept the draft; existing draft retained.")
