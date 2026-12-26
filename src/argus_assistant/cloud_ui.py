from threading import Event
from queue import Queue,Empty
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QLineEdit,QPlainTextEdit,QPushButton,QMessageBox
from .cloud import OpenAIProvider
from .security import Credentials
from .ai import Cancelled

class CloudPage(QWidget):
    KEY="openai-api-key"

    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.cancel=Event()
        self.events=Queue()
        self.busy=False
        layout=QVBoxLayout(self)
        self.status=QLabel("Optional cloud AI. Only the prompt you submit is sent. API billing and provider data policies apply. Local AI remains separate.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.key=QLineEdit()
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.key.setPlaceholderText("OpenAI API key")
        layout.addWidget(self.key)
        self.save=QPushButton("Save key in Windows Credential Manager")
        self.save.clicked.connect(self.save_key)
        layout.addWidget(self.save)
        self.remove=QPushButton("Remove saved key")
        self.remove.clicked.connect(self.remove_key)
        layout.addWidget(self.remove)
        self.model=QLineEdit()
        self.model.setPlaceholderText("Model ID available in your API account")
        layout.addWidget(self.model)
        self.prompt=QPlainTextEdit()
        self.prompt.setMaximumHeight(100)
        self.prompt.setPlaceholderText("Enter one prompt. Do not include private information unless you intend to transmit it.")
        layout.addWidget(self.prompt,1)
        self.send=QPushButton("Review and send to OpenAI")
        self.send.clicked.connect(self.submit)
        layout.addWidget(self.send)
        self.stop=QPushButton("Cancel response")
        self.stop.clicked.connect(lambda:self.cancel.set())
        layout.addWidget(self.stop)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.setInterval(50)
        self.controls()

    def controls(self):
        for widget in (self.save,self.remove,self.model,self.prompt,self.key,self.send):
            widget.setEnabled(not self.busy)
        self.stop.setEnabled(self.busy)

    def save_key(self):
        value=self.key.text().strip()
        try:
            OpenAIProvider(value,"validation")
            Credentials().store(self.KEY,value)
            self.key.clear()
            self.status.setText("Key saved to Windows Credential Manager.")
        except Exception:
            self.status.setText("Could not store key securely. No plaintext fallback.")

    def remove_key(self):
        try:
            vault=Credentials()
            if vault.get(self.KEY):
                vault.delete(self.KEY)
            self.key.clear()
            self.status.setText("Saved key removed.")
        except Exception:
            self.status.setText("Unable to access the Windows credential vault.")

    def submit(self):
        if self.busy:
            return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections are disabled. Enable optional providers in Settings first.")
            return
        prompt=self.prompt.toPlainText().strip()
        if not prompt or len(prompt)>8000:
            self.status.setText("Enter a prompt of 1–8,000 characters.")
            return
        try:
            provider=OpenAIProvider(Credentials().get(self.KEY),self.model.text().strip())
        except Exception:
            self.status.setText("Save an API key and enter a valid model ID first.")
            return
        if QMessageBox.question(self,"Approve external AI request",
            f"Send this {len(prompt)}-character prompt to OpenAI using {provider.model}? API charges may apply.")!=QMessageBox.StandardButton.Yes:
            self.status.setText("Cloud request not sent.")
            return
        self.cancel=Event()
        self.busy=True
        self.timer.start()
        self.controls()
        self.output.clear()
        self.status.setText("Cloud response in progress…")
        def work():
            try:
                for chunk in provider.stream(prompt,approved=True,cancel=self.cancel):
                    self.events.put(("text",chunk))
                self.events.put(("done","Response complete"))
            except Cancelled:
                self.events.put(("done","Cancelled · partial output"))
            except Exception:
                self.events.put(("done","Cloud request failed or incomplete. Check account, model and connection."))
        self.runtime.tasks.submit(work)

    def poll(self):
        for _ in range(128):
            try:
                kind,value=self.events.get_nowait()
            except Empty:
                break
            if kind=="text":
                self.output.insertPlainText(value)
            else:
                self.status.setText(value)
                self.busy=False
                self.timer.stop()
                self.controls()
