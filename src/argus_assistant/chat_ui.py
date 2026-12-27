from queue import Queue, Empty
from threading import Event
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPlainTextEdit, QComboBox,
    QPushButton, QCheckBox, QSizePolicy, QDialog,
)
from .ai import Ollama, Cancelled
from .hardware import detect_hardware, recommend_installed
from .model_routing import route_model

class ChatPage(QWidget):
    def __init__(self, runtime, provider=None):
        super().__init__()
        self.runtime = runtime
        self.provider = provider or Ollama()
        self.history = []
        self.events = Queue()
        self.cancel = Event()
        self.busy = False
        self.answer = ""
        self.catalog = []
        self.hardware = None
        self.active_model = None
        layout = QVBoxLayout(self)
        self.status = QLabel("Connect to local Ollama to discover installed models.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        layout.addWidget(self.status)
        controls = QHBoxLayout()
        self.models = QComboBox()
        self.models.setAccessibleName("Local model")
        controls.addWidget(self.models, 1)
        self.refresh = QPushButton("Find models")
        self.refresh.clicked.connect(self.discover)
        controls.addWidget(self.refresh)
        self.auto_route = QCheckBox("Auto route")
        self.auto_route.setToolTip("Use conservative local hardware and task/name hints rather than the manual selection.")
        controls.addWidget(self.auto_route)
        layout.addLayout(controls)
        self.consent = QCheckBox("I have disabled Ollama cloud features")
        consent_row=QHBoxLayout()
        consent_row.addWidget(self.consent)
        self.review_memory=QCheckBox("Review saved context")
        self.review_memory.setToolTip("For the next message only, find local memory excerpts and review which to include.")
        consent_row.addWidget(self.review_memory)
        layout.addLayout(consent_row)
        self.consent.toggled.connect(self.update_buttons)
        self.models.currentIndexChanged.connect(self.update_buttons)
        self.transcript = QPlainTextEdit()
        self.transcript.setReadOnly(True)
        self.transcript.setMinimumHeight(100)
        self.transcript.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Ignored)
        self.transcript.setAccessibleName("Conversation")
        layout.addWidget(self.transcript, 1)
        self.prompt = QPlainTextEdit()
        self.prompt.setPlaceholderText("Type your message…")
        self.prompt.setAccessibleName("Message")
        self.prompt.setMaximumHeight(90)
        self.prompt.setMinimumHeight(65)
        layout.addWidget(self.prompt)
        actions = QHBoxLayout()
        self.send = QPushButton("Send")
        self.send.clicked.connect(self.submit)
        actions.addWidget(self.send)
        self.stop = QPushButton("Cancel")
        self.stop.clicked.connect(self.cancel.set)
        actions.addWidget(self.stop)
        self.clear = QPushButton("New chat")
        self.clear.clicked.connect(self.reset)
        actions.addWidget(self.clear)
        layout.addLayout(actions)
        footer = QLabel("Conversation stays in this session. No automatic tools or file access.")
        footer.setWordWrap(True)
        footer.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        layout.addWidget(footer)
        layout.addStretch()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.setInterval(50)
        self.update_buttons()

    def update_buttons(self, *_):
        self.send.setEnabled(not self.busy and self.consent.isChecked() and self.models.count() > 0)
        self.refresh.setEnabled(not self.busy)
        self.stop.setEnabled(self.busy)
        self.clear.setEnabled(not self.busy)
        self.models.setEnabled(not self.busy)
        self.consent.setEnabled(not self.busy)
        self.review_memory.setEnabled(not self.busy)
        self.auto_route.setEnabled(not self.busy and self.hardware is not None and bool(self.catalog))

    def discover(self):
        if self.busy:
            return
        self.busy = True
        self.timer.start()
        self.status.setText("Checking local Ollama…")
        self.update_buttons()
        def work():
            try:
                if hasattr(self.provider,"catalog"):
                    catalog=self.provider.catalog()
                    recommended=None
                    hardware=None
                    try:
                        hardware=detect_hardware()
                        recommended=recommend_installed(catalog,hardware)
                    except Exception:
                        pass
                    self.events.put(("catalog",(catalog,recommended,hardware)))
                else:
                    self.events.put(("models", self.provider.models()))
            except Exception:
                self.events.put(("error", "Local Ollama is unavailable. Start it and install a local model."))
        self.runtime.tasks.submit(work)

    def reset(self):
        if not self.busy:
            self.history.clear()
            self.transcript.clear()
            self.status.setText("New conversation")

    def submit(self):
        prompt = self.prompt.toPlainText().strip()
        if self.busy or not self.consent.isChecked() or not self.models.currentText() or not prompt:
            return
        if len(prompt) > 8000:
            self.status.setText("Message exceeds 8,000 characters.")
            return
        if len(self.history) >= 200:
            self.status.setText("Start a new conversation to continue.")
            return
        model = self.models.currentText()
        route = None
        if self.auto_route.isChecked():
            route = route_model(self.catalog,self.hardware,prompt) if self.hardware is not None else None
            if route is None:
                self.status.setText("No conservative automatic route. Disable Auto route and select a model manually.")
                return
            model = route.name
        if self.review_memory.isChecked():
            prompt=self.approve_context(prompt)
            if prompt is None:return
            self.review_memory.setChecked(False)
        self.active_model = model
        self.prompt.clear()
        self.answer = ""
        self.cancel = Event()
        self.history.append({"role": "user", "content": prompt})
        context = list(self.history[-39:])
        while sum(len(m["content"]) for m in context) > 24000 and len(context) > 1:
            context.pop(0)
        while context and context[0]["role"] == "assistant":
            context.pop(0)
        self.busy = True
        self.timer.start()
        self.status.setText(f"Generating locally with {model}" + (f" ({route.task}; {route.reason})" if route else "") + "…")
        self.update_buttons()
        self.render()
        def work():
            try:
                for chunk in self.provider.stream(model, context, self.cancel):
                    self.events.put(("chunk", chunk))
                self.events.put(("done", None))
            except Cancelled:
                self.events.put(("error", "Response cancelled."))
            except Exception:
                self.events.put(("error", "Local generation failed. Check Ollama and the selected model."))
        self.runtime.tasks.submit(work)

    def approve_context(self,prompt):
        from .memory import MemoryStore
        from .security import Credentials
        from .memory_retrieval import suggestions,context_prompt
        from .memory_retrieval_ui import ContextReviewDialog
        try:
            if not self.runtime.config.memory_permission("draft"):
                self.status.setText("New memory context is disabled in Settings. Uncheck Review saved context to send without it.")
                return None
            store=MemoryStore(self.runtime.config.root/"memory.db",Credentials())
            entries=suggestions(prompt,store.list())
            if not entries:
                self.status.setText("No matching saved context. Uncheck Review saved context to send without it.")
                return None
            dialog=ContextReviewDialog(entries,self)
            try:
                if dialog.exec()!=QDialog.DialogCode.Accepted:return None
                if not self.runtime.config.memory_permission("draft"):
                    self.status.setText("Memory context permission was withdrawn.")
                    return None
                return context_prompt(prompt,dialog.selected())
            finally:
                dialog.deleteLater()
        except ValueError as exc:
            self.status.setText(str(exc))
        except Exception:
            self.status.setText("Encrypted memory is unavailable. Your draft was preserved.")
        return None

    def render(self):
        text = "\n\n".join(("You" if m["role"] == "user" else "ARGUS") + "\n" + m["content"] for m in self.history)
        if self.answer:
            text += "\n\nARGUS\n" + self.answer
        self.transcript.setPlainText(text)
        bar = self.transcript.verticalScrollBar()
        bar.setValue(bar.maximum())

    def poll(self):
        changed = False
        for _ in range(128):
            try:
                kind, value = self.events.get_nowait()
            except Empty:
                break
            if kind == "chunk":
                self.answer += value
                changed = True
            else:
                if kind == "catalog":
                    self.catalog,recommended,self.hardware=value
                    names=[m["name"] for m in self.catalog]
                    self.models.clear()
                    self.models.addItems(names)
                    if recommended:
                        self.models.setCurrentText(recommended)
                        self.status.setText(f"Suggested {recommended} using model file size and available RAM/VRAM. Not a speed or compatibility guarantee.")
                    else:
                        self.status.setText("Select an installed model; no conservative size recommendation available." if names else "No installed local models found.")
                elif kind == "models":
                    self.catalog=[]
                    self.hardware=None
                    self.auto_route.setChecked(False)
                    self.models.clear()
                    self.models.addItems(value)
                    self.status.setText("Select an installed model." if value else "No installed local models found.")
                elif kind == "done":
                    self.history.append({"role": "assistant", "content": self.answer})
                    self.answer = ""
                    self.status.setText(f"Response complete · {self.active_model}")
                    changed = True
                elif kind == "error":
                    if self.status.text() == "Checking local Ollama…":
                        self.catalog=[]
                        self.hardware=None
                        self.models.clear()
                        self.auto_route.setChecked(False)
                    self.answer = ""
                    self.status.setText(value)
                    changed = True
                self.busy = False
                self.timer.stop()
                self.update_buttons()
        if changed:
            self.render()
