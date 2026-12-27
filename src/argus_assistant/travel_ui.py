from PySide6.QtCore import QTimer,QUrl,Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QComboBox,QLineEdit,QPushButton,QPlainTextEdit,QMessageBox
from .travel import PATHS,SOURCE_LINKS,ATTRIBUTION,TravelClient

class TravelPage(QWidget):
    def __init__(self,runtime,previews):
        super().__init__()
        self.runtime=runtime
        self.previews=previews
        self.future=None
        layout=QVBoxLayout(self)
        self.status=QLabel("TfL data covers London only. For England's strategic road network, open the official National Highways updates below.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.kind=QComboBox()
        self.kind.addItems(list(PATHS))
        layout.addWidget(self.kind)
        self.key=QLineEdit()
        self.key.setPlaceholderText("Registered TfL application key")
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.key.setMaxLength(128)
        self.app_id=QLineEdit()
        self.app_id.setMaxLength(128)
        self.app_id.setPlaceholderText("Application ID (if required by your registration)")
        layout.addWidget(self.key)
        layout.addWidget(self.app_id)
        self.fetch=QPushButton("Approve transport status lookup")
        self.fetch.clicked.connect(self.collect)
        layout.addWidget(self.fetch)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        source=QLabel(ATTRIBUTION)
        source.setWordWrap(True)
        layout.addWidget(source)
        for name,url in SOURCE_LINKS.items():
            button=QPushButton(name)
            button.clicked.connect(lambda checked=False,url=url:self.open_source(url))
            layout.addWidget(button)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        if not self.key.text().strip():
            self.status.setText("Register for a TfL key first; no provider data was requested.")
            return
        kind=self.kind.currentText()
        if QMessageBox.question(self,"Approve TfL lookup",f"Request {kind} status using your API credential? Only the selected service and key are sent to api.tfl.gov.uk. No personal location.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        if not self.runtime.config.external_allowed():return
        key=self.key.text().strip()
        app_id=self.app_id.text().strip()
        self.key.clear()
        self.previews.pop(kind,None)
        self.output.clear()
        self.kind.setEnabled(False)
        self.fetch.setEnabled(False)
        self.status.setText("Requesting official London transport status…")
        self.future=self.runtime.tasks.submit(TravelClient().fetch,kind,key,app_id,True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            preview=self.future.result()
            self.previews[preview.kind]=preview
            self.output.setPlainText("\n".join([f"{preview.kind} · {preview.retrieved_at}",*preview.rows,ATTRIBUTION]))
            self.status.setText("TfL snapshot · only London · briefing freshness 5 minutes")
        except Exception:
            self.status.setText("TfL lookup unavailable. Check API credentials or provider availability.")
        self.future=None
        self.timer.stop()
        self.fetch.setEnabled(True)
        self.kind.setEnabled(True)

    def open_source(self,url):
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        if QMessageBox.question(self,"Open travel source",f"Open {url} in the default browser?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            QDesktopServices.openUrl(QUrl(url))
