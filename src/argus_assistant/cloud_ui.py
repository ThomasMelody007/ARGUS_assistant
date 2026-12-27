from threading import Event
from queue import Queue,Empty
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QLineEdit,QPlainTextEdit,QPushButton,QMessageBox,QComboBox
from .cloud import OpenAIProvider
from .anthropic_cloud import AnthropicProvider,CloudRefusal
from .security import Credentials
from .ai import Cancelled

class CloudPage(QWidget):
    KEY="openai-api-key"
    CLAUDE_KEY="anthropic-api-key"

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
        self.provider_choice=QComboBox()
        self.provider_choice.setAccessibleName("Cloud AI provider")
        self.provider_choice.addItems(["OpenAI","Claude (Anthropic)"])
        layout.addWidget(self.provider_choice)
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
        self.provider_choice.currentIndexChanged.connect(self.provider_changed)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.setInterval(50)
        self.controls()

    def provider_details(self):
        if self.provider_choice.currentIndex()==1:
            return "Claude (Anthropic)",self.CLAUDE_KEY,AnthropicProvider
        return "OpenAI",self.KEY,OpenAIProvider

    def provider_changed(self,*_):
        name,_,_=self.provider_details()
        self.key.clear()
        self.model.clear()
        self.output.clear()
        self.key.setPlaceholderText("Claude workspace developer API key" if name!="OpenAI" else "OpenAI API key")
        self.send.setText("Review and send to "+name)
        self.status.setText("Selected "+name+". Only the current prompt will be sent after approval. API billing and provider data policies apply.")

    def controls(self):
        for widget in (self.provider_choice,self.save,self.remove,self.model,self.prompt,self.key,self.send):
            widget.setEnabled(not self.busy)
        self.stop.setEnabled(self.busy)

    def save_key(self):
        value=self.key.text().strip()
        try:
            name,key_name,provider_type=self.provider_details()
            provider_type(value,"validation")
            Credentials().store(key_name,value)
            self.key.clear()
            self.status.setText(name+" key saved to Windows Credential Manager.")
        except Exception:
            self.status.setText("Could not store key securely. No plaintext fallback.")

    def remove_key(self):
        name,key_name,_=self.provider_details()
        if QMessageBox.question(self,"Remove saved provider key",f"Remove the saved {name} API key from Windows Credential Manager?",
                                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        try:
            vault=Credentials()
            if vault.get(key_name):
                vault.delete(key_name)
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
        name,key_name,provider_type=self.provider_details()
        model=self.model.text().strip()
        try:provider_type("validation",model)
        except Exception:
            self.status.setText("Enter a valid model ID first.")
            return
        if QMessageBox.question(self,"Approve external AI request",
            f"Send this {len(prompt)}-character prompt to {name} using {model}? API charges and provider data policies apply.",
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:
            self.status.setText("Cloud request not sent.")
            return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections are disabled. Cloud request not sent.")
            return
        try:provider=provider_type(Credentials().get(key_name),model)
        except Exception:
            self.status.setText("Save an API key for the selected provider first.")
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
            except CloudRefusal:
                self.events.put(("clear",None))
                self.events.put(("done","Provider declined the request. Partial text discarded."))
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
            elif kind=="clear":
                self.output.clear()
            else:
                self.status.setText(value)
                self.busy=False
                self.timer.stop()
                self.controls()
