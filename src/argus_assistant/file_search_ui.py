from datetime import datetime
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QLineEdit,QFileDialog,QPlainTextEdit
from .file_search import search_names

class FileSearchPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.root=None
        self.future=None
        layout=QVBoxLayout(self)
        self.status=QLabel("Choose a local folder. Search names only; file contents are not read.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.select=QPushButton("Choose search folder")
        self.select.clicked.connect(self.choose)
        layout.addWidget(self.select)
        self.query=QLineEdit()
        self.query.setPlaceholderText("File or folder name")
        self.query.returnPressed.connect(self.start)
        layout.addWidget(self.query)
        self.search=QPushButton("Find recent matches")
        self.search.clicked.connect(self.start)
        layout.addWidget(self.search)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.setInterval(200)

    def choose(self):
        path=QFileDialog.getExistingDirectory(self,"Choose permitted folder")
        if path:
            self.root=path
            self.status.setText(f"Selected: {path}")
            self.output.clear()

    def start(self):
        if not self.root or self.future is not None or not self.query.text().strip():
            return
        self.select.setEnabled(False)
        self.search.setEnabled(False)
        self.status.setText("Searching selected folder names…")
        self.future=self.runtime.tasks.submit(search_names,self.root,self.query.text())
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():
            return
        try:
            rows,limited=self.future.result()
            self.output.setPlainText("\n".join(f"{datetime.fromtimestamp(r.modified):%Y-%m-%d %H:%M} · {r.kind} · {r.relative_path}" for r in rows) or "No names matched.")
            self.status.setText(f"{len(rows)} matches"+(" · search limited; select a narrower folder" if limited else ""))
        except Exception:
            self.status.setText("Folder search unavailable.")
        self.future=None
        self.timer.stop()
        self.select.setEnabled(True)
        self.search.setEnabled(True)
