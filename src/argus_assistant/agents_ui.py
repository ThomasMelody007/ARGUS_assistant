from threading import Event
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QComboBox,QPushButton,QPlainTextEdit,QMessageBox,QLineEdit
from .agents import default_registry,suggest_agent
from .security import Risk

class AgentsPage(QWidget):
    def __init__(self,runtime,registry=None):
        super().__init__()
        self.registry=registry or default_registry(runtime)
        self.runtime=runtime
        self.cancel=Event()
        self.future=None
        self.risks=dict(self.registry.agents())
        layout=QVBoxLayout(self)
        self.choice=QComboBox()
        self.choice.addItems(list(self.risks))
        layout.addWidget(self.choice)
        self.intent=QLineEdit()
        self.intent.setPlaceholderText("Describe the summary you need")
        layout.addWidget(self.intent)
        suggest=QPushButton("Suggest a specialist")
        suggest.clicked.connect(self.suggest)
        layout.addWidget(suggest)
        self.status=QLabel("Fixed-function local specialists. Sensitive summaries require approval each time.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.run=QPushButton("Run selected agent")
        self.run.clicked.connect(self.start)
        layout.addWidget(self.run)
        self.stop=QPushButton("Cancel result")
        self.stop.setEnabled(False)
        self.stop.clicked.connect(self.cancel_result)
        layout.addWidget(self.stop)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.setInterval(150)

    def suggest(self):
        name=suggest_agent(self.intent.text())
        if name and name in self.risks:
            self.choice.setCurrentText(name)
            self.status.setText(f"Suggested: {name}. Review it, then choose Run; no agent has executed.")
        else:
            self.status.setText("No single clear specialist. Choose one manually.")

    def start(self):
        if self.future is not None:
            return
        name=self.choice.currentText()
        if name not in self.risks:
            return
        approved=False
        if self.risks[name] is not Risk.READ_LOCAL:
            approved=QMessageBox.question(self,"Approve sensitive access",
                f"Allow {name} to read your local personal data for this run?")==QMessageBox.StandardButton.Yes
            if not approved:
                self.status.setText("Access declined.")
                return
        self.cancel=Event()
        self.output.clear()
        self.run.setEnabled(False)
        self.stop.setEnabled(True)
        self.status.setText("Agent running…")
        self.future=self.runtime.tasks.submit(self.registry.execute,name,approved,self.cancel)
        self.timer.start()

    def cancel_result(self):
        self.cancel.set()
        self.status.setText("Cancellation requested; pending result will be discarded.")

    def poll(self):
        if self.future is None or not self.future.done():
            return
        try:
            result=self.future.result()
            if self.cancel.is_set():
                self.status.setText("Cancelled")
            else:
                self.output.setPlainText(result.output)
                self.status.setText(f"{result.agent} · {result.status} · {result.timestamp}")
        except Exception:
            self.status.setText("Agent failed.")
        finally:
            self.future=None
            self.timer.stop()
            self.run.setEnabled(True)
            self.stop.setEnabled(False)
