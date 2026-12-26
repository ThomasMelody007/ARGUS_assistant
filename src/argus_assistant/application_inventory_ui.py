from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QPlainTextEdit
from .application_inventory import installed_apps


class ApplicationInventoryPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.future=None
        layout=QVBoxLayout(self)
        self.status=QLabel('Read-only Windows registered application inventory. Some portable and Store apps may not be listed.')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.refresh=QPushButton('Discover registered applications')
        self.refresh.clicked.connect(self.start)
        layout.addWidget(self.refresh)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setAccessibleName('Registered applications')
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def start(self):
        if self.future is not None:return
        self.refresh.setEnabled(False)
        self.status.setText('Reading Windows application registration…')
        self.future=self.runtime.tasks.submit(installed_apps)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            rows,limited=self.future.result()
            self.output.setPlainText('\n'.join(' · '.join(filter(None,(r['name'],r['version'],r['publisher']))) for r in rows) or 'No registered applications found.')
            self.status.setText(f'{len(rows)} registered application(s)'+(' · result limit reached' if limited else '')+'. Read-only listing; no apps executed.')
        except Exception:
            self.status.setText('Application inventory unavailable.')
        self.future=None
        self.timer.stop()
        self.refresh.setEnabled(True)
