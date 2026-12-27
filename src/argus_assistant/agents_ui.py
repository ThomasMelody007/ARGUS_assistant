from threading import Event
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QComboBox,QPushButton,QPlainTextEdit,QMessageBox,QLineEdit,QDialog,QCheckBox,QDialogButtonBox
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
        self.batch=QPushButton("Run a group of specialists")
        self.batch.clicked.connect(self.choose_batch)
        layout.addWidget(self.batch)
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

    def choose_batch(self):
        if self.future is not None:return
        dialog=QDialog(self)
        dialog.setWindowTitle("Collaborative local specialist report")
        layout=QVBoxLayout(dialog)
        layout.addWidget(QLabel("Choose up to six specialists. Each sensitive source needs separate approval."))
        choices={}
        for name,risk in self.risks.items():
            if risk is Risk.EXTERNAL:continue
            box=QCheckBox(name+(" · approval required" if risk is Risk.SENSITIVE else ""))
            choices[name]=box
            layout.addWidget(box)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec()!=QDialog.DialogCode.Accepted:return
        names=[name for name,box in choices.items() if box.isChecked()]
        if not 1<=len(names)<=6:
            self.status.setText("Choose one to six specialists.")
            return
        granted=[]
        for name in names:
            if self.risks[name] is Risk.SENSITIVE:
                if QMessageBox.question(self,"Approve sensitive access",f"Allow {name} to read its local data for this report?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:
                    self.status.setText("Group cancelled; no agents started.")
                    return
                granted.append(name)
        self.cancel=Event()
        self.output.clear()
        self.run.setEnabled(False)
        self.batch.setEnabled(False)
        self.stop.setEnabled(True)
        self.status.setText("Collecting separately approved local specialist reports…")
        self.future=self.runtime.tasks.submit(self.registry.execute_batch,names,granted,self.cancel)
        self.timer.start()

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
        self.batch.setEnabled(False)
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
            elif isinstance(result,list):
                self.output.setPlainText("\n\n".join(f"{r.agent} · {r.status} · {r.timestamp}\n{r.output}" for r in result))
                self.status.setText("Grouped report ready · locally collected; no model or external requests")
            else:
                self.output.setPlainText(result.output)
                self.status.setText(f"{result.agent} · {result.status} · {result.timestamp}")
        except Exception:
            self.status.setText("Agent failed.")
        finally:
            self.future=None
            self.timer.stop()
            self.run.setEnabled(True)
            self.batch.setEnabled(True)
            self.stop.setEnabled(False)
