from PySide6.QtCore import QTimer
from dataclasses import replace
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QFileDialog, QMessageBox, QInputDialog
from .research import extract, search, evidence_report, summarisation_prompt
from .source_review import review_sources
from pathlib import Path
from .semantic_ui import SemanticControl
from .semantic_index import DocumentVectorIndex
from .memory import MemoryStore
from .security import Credentials

class ResearchPage(QWidget):
    def __init__(self, runtime, local_chat=None):
        super().__init__()
        self.runtime = runtime
        self.local_chat = local_chat
        self.passages = []
        self.future = None
        self.workspace_locked=False
        self.discard=False
        layout = QVBoxLayout(self)
        self.status = QLabel("Select up to 10 local documents. Files are read only; not sent externally.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.add = QPushButton("Select documents")
        self.add.clicked.connect(self.select)
        layout.addWidget(self.add)
        row = QHBoxLayout()
        self.query = QLineEdit()
        self.query.setPlaceholderText("Search document contents")
        self.query.returnPressed.connect(self.search)
        row.addWidget(self.query)
        button = QPushButton("Search")
        button.clicked.connect(self.search)
        row.addWidget(button)
        layout.addLayout(row)
        report=QPushButton("Compare documents / evidence report")
        report.clicked.connect(self.report)
        evidence=QHBoxLayout()
        evidence.addWidget(report)
        freshness=QPushButton("Review source dates")
        freshness.clicked.connect(self.review_dates)
        evidence.addWidget(freshness)
        layout.addLayout(evidence)
        if local_chat:
            summary=QPushButton("Prepare local AI summary prompt")
            summary.clicked.connect(self.summarise)
            layout.addWidget(summary)
        export=QPushButton("Export displayed evidence as text")
        export.clicked.connect(self.export)
        layout.addWidget(export)
        vision=QPushButton("Open local image analysis")
        vision.clicked.connect(self.open_vision)
        layout.addWidget(vision)
        self.results = QPlainTextEdit()
        self.results.setReadOnly(True)
        layout.addWidget(self.results, 1)
        index=lambda:DocumentVectorIndex(MemoryStore(runtime.config.root/"research.db",Credentials(),key_name="research-encryption-key"))
        self.semantic=SemanticControl(runtime,lambda:[(f"{p.source} · {p.location}",p.text) for p in self.passages],document_index=index)
        layout.addWidget(self.semantic,1)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.setInterval(150)

    def set_workspace_locked(self,locked):
        self.workspace_locked=locked
        self.semantic.set_workspace_locked(locked)
        if locked:
            self.discard=True
            self.passages=[]
            self.query.clear()
            self.results.clear()
            if self.future is not None:self.future.cancel()
            self.status.setText("Document preview cleared for privacy lock. Select documents again after unlocking.")
        self.add.setEnabled(not locked and self.future is None)

    def open_vision(self):
        if self.workspace_locked:return
        from .local_vision_ui import LocalVisionDialog
        dialog=LocalVisionDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def select(self):
        if self.workspace_locked or self.future is not None:
            return
        files, _ = QFileDialog.getOpenFileNames(self, "Choose documents", "", "Documents (*.txt *.md *.csv *.log *.pdf *.docx *.xlsx)")
        if not files or self.workspace_locked:
            return
        if len(files) > 10:
            self.status.setText("Select no more than 10 documents at once.")
            return
        self.discard=False
        self.add.setEnabled(False)
        self.status.setText("Reading selected files locally…")
        def work():
            passages, failed = [], 0
            for index,file in enumerate(files,1):
                try:
                    passages.extend(replace(p,source=f"[Document {index}] {p.source}") for p in extract(file))
                except Exception:
                    failed += 1
            return passages, failed
        self.future = self.runtime.tasks.submit(work)
        self.timer.start()

    def poll(self):
        if self.future is not None and self.future.done():
            try:
                passages, failures = self.future.result()
                if self.discard or self.workspace_locked:
                    self.status.setText("Pending document preview discarded.")
                else:
                    self.passages=passages
                    self.status.setText(f"Indexed {len(self.passages)} passages locally · {failures} file(s) unavailable. Search is limited to extracted text.")
                    self.results.clear()
            except Exception:
                self.status.setText("Pending document preview discarded." if self.discard else "Document indexing failed.")
            self.future = None
            self.timer.stop()
            self.add.setEnabled(not self.workspace_locked)

    def search(self):
        if self.workspace_locked:return
        results = search(self.passages, self.query.text())
        self.results.setPlainText("\n\n".join(f"[{p.source} · {p.location}]\nFile modified (UTC): {p.modified_at or 'unknown'} (not publication date)\n{p.text[:2500]}" for p in results) or "No matches in the selected documents.")


    def report(self):
        if self.workspace_locked:return
        try:
            self.results.setPlainText(evidence_report(self.passages,self.query.text()))
        except ValueError:
            self.status.setText("Enter a research query of 1–300 characters.")

    def review_dates(self):
        if self.workspace_locked:return
        days,ok=QInputDialog.getInt(self,"Review threshold","Flag file metadata older than how many days?",365,1,3650)
        if ok and not self.workspace_locked:self.results.setPlainText(review_sources(self.passages,days))

    def summarise(self):
        if self.workspace_locked:return
        try:
            prompt=summarisation_prompt(self.passages,self.query.text())
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        if QMessageBox.question(self,"Prepare local document summary","Put bounded excerpts and source labels into the local chat editor? Nothing is submitted automatically; review the text first.")==QMessageBox.StandardButton.Yes:
            if not self.workspace_locked:self.local_chat(prompt)

    def export(self):
        if self.workspace_locked:return
        if not self.results.toPlainText():
            return
        path,_=QFileDialog.getSaveFileName(self,"Export local evidence (plaintext)","ARGUS-evidence.txt","Text files (*.txt)")
        if path and not self.workspace_locked:
            try:
                with Path(path).open("x",encoding="utf-8") as file:
                    file.write(self.results.toPlainText())
                self.status.setText("Evidence exported. The text file is not encrypted.")
            except OSError:
                self.status.setText("Choose a new writable filename; existing files are not overwritten.")
