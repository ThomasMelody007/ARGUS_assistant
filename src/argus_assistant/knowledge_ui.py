from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QCheckBox,QLineEdit,QPushButton,QPlainTextEdit
from .knowledge import SOURCES,local_search
from .security import Credentials


class KnowledgePage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.future=None
        layout=QVBoxLayout(self)
        self.status=QLabel('Search explicitly selected encrypted local sources. No model or external service is used.')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        sources=QHBoxLayout()
        self.sources={}
        for label in SOURCES:
            box=QCheckBox(label)
            self.sources[label]=box
            sources.addWidget(box)
        layout.addLayout(sources)
        self.query=QLineEdit()
        self.query.setPlaceholderText('Search saved personal knowledge')
        self.query.setMaxLength(300)
        self.query.returnPressed.connect(self.start)
        layout.addWidget(self.query)
        self.search=QPushButton('Search selected sources')
        self.search.clicked.connect(self.start)
        layout.addWidget(self.search)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setAccessibleName('Local knowledge matches')
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def start(self):
        if self.future is not None:return
        selected=[name for name,box in self.sources.items() if box.isChecked()]
        query=self.query.text().strip()
        if not selected or not query:
            self.status.setText('Choose at least one source and enter a search term.')
            return
        self.output.clear()
        self.search.setEnabled(False)
        self.status.setText('Searching selected local records…')
        def work():return local_search(self.runtime.config.root,Credentials(),query,selected)
        self.future=self.runtime.tasks.submit(work)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            rows,unavailable,limited=self.future.result()
            self.output.setPlainText('\n\n'.join(f'[{r.source}] {r.title}\n{r.excerpt}' for r in rows) or 'No matching records in the available selected sources.')
            self.status.setText(f'{len(rows)} match(es)'+(' · result limit reached' if limited else '')+(' · unavailable: '+', '.join(unavailable) if unavailable else ''))
        except Exception:
            self.status.setText('Encrypted knowledge search unavailable.')
        self.future=None
        self.timer.stop()
        self.search.setEnabled(True)
