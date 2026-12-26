from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QLineEdit,QCheckBox,QPushButton,QPlainTextEdit,QMessageBox
from .semantic import LocalEmbeddings,rank_texts

class SemanticControl(QWidget):
    def __init__(self,runtime,sources):
        super().__init__()
        self.runtime=runtime
        self.sources=sources
        self.future=None
        layout=QVBoxLayout(self)
        self.status=QLabel("Optional local semantic search · use a separately installed Ollama embedding model. Only the first 60 loaded passages/records are considered; each is limited to 2,000 characters.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.model=QLineEdit()
        self.model.setPlaceholderText("Installed local embedding model ID")
        layout.addWidget(self.model)
        self.query=QLineEdit()
        self.query.setPlaceholderText("Semantic search query")
        layout.addWidget(self.query)
        self.consent=QCheckBox("I have disabled Ollama cloud features")
        layout.addWidget(self.consent)
        self.button=QPushButton("Run local semantic search")
        self.button.clicked.connect(self.start)
        layout.addWidget(self.button)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.setInterval(200)

    def start(self):
        if self.future is not None:
            return
        model=self.model.text().strip()
        query=self.query.text().strip()
        if not self.consent.isChecked() or not model or not 1<=len(query)<=1000:
            self.status.setText("Confirm local-only Ollama, enter an embedding model and a query.")
            return
        records=list(self.sources())[:60]
        if not records:
            self.status.setText("Load local records or select documents first.")
            return
        if QMessageBox.question(self,"Approve local embedding search",f"Process {len(records)} loaded excerpts using the selected local Ollama embedding model?")==QMessageBox.StandardButton.Yes:
            self.button.setEnabled(False)
            self.status.setText("Searching with local embeddings…")
            self.output.clear()
            def work():
                rankings=rank_texts(LocalEmbeddings(),model,query,[text for _,text in records])
                return [(records[index],score) for index,score in rankings]
            self.future=self.runtime.tasks.submit(work)
            self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():
            return
        try:
            matches=self.future.result()
            self.output.setPlainText("\n\n".join(f"{label} · similarity {score:.3f}\n{text[:1500]}" for (label,text),score in matches))
            self.status.setText("Local ranking ready. Similarity is not factual confidence.")
        except Exception:
            self.status.setText("Local embedding model unavailable or returned invalid vectors.")
        self.future=None
        self.timer.stop()
        self.button.setEnabled(True)
