from datetime import datetime
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QPlainTextEdit,QFileDialog
from .document_discovery import discover


class DocumentDiscoveryPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.future=None
        layout=QVBoxLayout(self)
        self.status=QLabel('Discover supported documents in a selected folder. Names and modification times only; contents are not opened.')
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.choose=QPushButton('Choose folder and discover')
        self.choose.clicked.connect(self.start)
        layout.addWidget(self.choose)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setAccessibleName('Discovered document names')
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def start(self):
        if self.future is not None: return
        folder=QFileDialog.getExistingDirectory(self,'Choose document discovery folder')
        if not folder: return
        self.output.clear()
        self.choose.setEnabled(False)
        self.status.setText('Discovering names in selected directory…')
        self.future=self.runtime.tasks.submit(discover,folder)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done(): return
        try:
            rows,limited=self.future.result()
            self.output.setPlainText('\n'.join(f'{datetime.fromtimestamp(modified):%d %b %Y %H:%M} · {name}' for name,modified in rows) or 'No supported documents found.')
            self.status.setText(f'{len(rows)} supported document(s) listed'+(' · limited results; choose a narrower folder' if limited else '')+'. To read files, explicitly select them in Local documents.')
        except Exception:
            self.status.setText('Could not discover documents in the selected folder.')
        self.future=None
        self.timer.stop()
        self.choose.setEnabled(True)
