from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QPushButton,QPlainTextEdit,QFileDialog,QMessageBox,QInputDialog
from .email_import import load_eml,email_summary_prompt

class EmailImportDialog(QDialog):
    def __init__(self,runtime,local_chat,parent=None):
        super().__init__(parent)
        self.runtime=runtime
        self.local_chat=local_chat
        self.future=None
        self.message=None
        self.setWindowTitle("Read local email file")
        self.resize(640,480)
        layout=QVBoxLayout(self)
        self.status=QLabel("Read a selected EML file locally. Only plaintext is shown; attachments and HTML are not opened. Nothing is automatically saved or sent.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.open=QPushButton("Choose local .eml file")
        self.open.clicked.connect(self.select_file)
        layout.addWidget(self.open)
        self.headers=QLabel("No email selected")
        self.headers.setWordWrap(True)
        self.headers.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.headers)
        self.body=QPlainTextEdit()
        self.body.setReadOnly(True)
        layout.addWidget(self.body,1)
        self.prepare=QPushButton("Prepare summary or reply prompt in local AI")
        self.prepare.setEnabled(False)
        self.prepare.clicked.connect(self.handoff)
        layout.addWidget(self.prepare)
        self.timer=QTimer(self)
        self.timer.setInterval(150)
        self.timer.timeout.connect(self.poll)

    def select_file(self):
        if self.future is not None:return
        path,_=QFileDialog.getOpenFileName(self,"Choose local email file","","Email (*.eml)")
        if not path:return
        self.message=None
        self.headers.setText("Reading local email…")
        self.body.clear()
        self.prepare.setEnabled(False)
        self.open.setEnabled(False)
        self.future=self.runtime.tasks.submit(load_eml,path)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            msg=self.future.result()
            self.message=msg
            self.headers.setText(f"Subject: {msg.subject or 'none'}\nFrom: {msg.sender or 'unknown'}\nDate header (unverified): {msg.date_header or 'unknown'}\nParts marked attachment: {msg.attachment_parts}")
            self.body.setPlainText(msg.body or "No plaintext body available. HTML and attachments are not opened.")
            self.prepare.setEnabled(bool(msg.body.strip()))
            self.status.setText("Local plaintext preview only."+(" Body truncated at 12,000 characters." if msg.truncated else ""))
        except Exception:
            self.message=None
            self.headers.setText("Email unavailable.")
            self.status.setText("Could not read local EML. Choose a regular message under 2 MiB.")
        self.future=None
        self.timer.stop()
        self.open.setEnabled(True)

    def handoff(self):
        if self.message is None:return
        purpose,ok=QInputDialog.getMultiLineText(self,"Local email assistance","Describe the summary or reply draft you want:","Summarise this email and list any explicitly stated action items.")
        if not ok:return
        try:prompt=email_summary_prompt(self.message,purpose)
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        if QMessageBox.question(self,"Prepare local chat draft","Copy the subject and bounded plaintext excerpt into the editable local chat prompt? Sender/date headers and attachments are omitted. Review and redact before sending.")!=QMessageBox.StandardButton.Yes:return
        if self.local_chat(prompt) is not False:self.accept()
        else:self.status.setText("Local chat did not accept a new draft. Existing chat draft was retained.")

    def done(self,result):
        self.timer.stop()
        super().done(result)
