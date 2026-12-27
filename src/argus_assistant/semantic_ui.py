from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QCheckBox,QPushButton,QPlainTextEdit,QMessageBox
from .semantic import LocalEmbeddings,rank_texts
from .semantic_index import MemoryVectorIndex,indexed_rank

class SemanticControl(QWidget):
    def __init__(self,runtime,sources,memory_store=None):
        super().__init__()
        self.runtime=runtime
        self.sources=sources
        self.future=None
        self.memory_store=memory_store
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
        if memory_store is not None:
            row=QHBoxLayout()
            self.persist=QCheckBox("Reuse encrypted memory vectors")
            self.persist.setToolTip("Store only model-bound derived vectors, encrypted with memories. Edits and deletions invalidate them. Queries are not retained.")
            row.addWidget(self.persist,1)
            self.clear_index=QPushButton("Clear vectors")
            self.clear_index.clicked.connect(self.remove_index)
            row.addWidget(self.clear_index)
            layout.addLayout(row)
        self.button=QPushButton("Run local semantic search")
        self.button.clicked.connect(self.start)
        layout.addWidget(self.button)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.setInterval(200)

    def remove_index(self):
        if self.future is not None:return
        if QMessageBox.question(self,"Clear memory vectors","Delete the encrypted derived vector snapshot? Saved memories will be kept.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        try:
            MemoryVectorIndex(self.memory_store()).clear()
            self.status.setText("Encrypted derived vectors cleared. Saved memories kept.")
        except Exception:
            self.status.setText("Could not clear derived vectors. Secure memory storage unavailable.")

    def permission_granted(self):
        if self.memory_store is None:return True
        try:return self.runtime.config.memory_permission("embeddings")
        except Exception:return False

    def start(self):
        if self.future is not None:
            return
        if not self.permission_granted():
            self.status.setText("New memory embedding searches are disabled or unavailable in Settings.")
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
        persistent=self.memory_store is not None and self.persist.isChecked()
        extra=" Derived vectors will be retained encrypted with your memories; query text is not retained." if persistent else " No new vectors will be retained."
        if QMessageBox.question(self,"Approve local embedding search",f"Process {len(records)} loaded excerpts using the selected local Ollama embedding model?"+extra,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            if not self.permission_granted():
                self.status.setText("New memory embedding searches are disabled or unavailable in Settings.")
                return
            try:
                index=MemoryVectorIndex(self.memory_store()) if persistent else None
            except Exception:
                self.status.setText("Encrypted vector storage unavailable.")
                return
            self.button.setEnabled(False)
            if self.memory_store is not None:
                self.persist.setEnabled(False)
                self.clear_index.setEnabled(False)
            self.status.setText("Searching with local embeddings…")
            self.output.clear()
            def work():
                provider=LocalEmbeddings()
                texts=[text for _,text in records]
                rankings=indexed_rank(provider,index,model,query,texts) if index is not None else rank_texts(provider,model,query,texts)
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
        except ValueError as exc:
            self.status.setText(str(exc))
        except Exception:
            self.status.setText("Local embedding model unavailable or returned invalid vectors.")
        self.future=None
        self.timer.stop()
        self.button.setEnabled(True)
        if self.memory_store is not None:
            self.persist.setEnabled(True)
            self.clear_index.setEnabled(True)
