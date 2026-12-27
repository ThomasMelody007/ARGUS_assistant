import html,time
from PySide6.QtCore import Qt,QTimer,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QComboBox,QPushButton,QTextBrowser,QMessageBox
from .uk_weather_warnings import REGIONS,UKWarningClient,official_link,WARNINGS

class UKWarningsDialog(QDialog):
    def __init__(self,runtime,parent=None,client=None):
        super().__init__(parent)
        self.runtime=runtime
        self.client=client or UKWarningClient()
        self.future=None
        self.last_request=None
        self.setWindowTitle("UK weather warnings · Met Office")
        self.resize(650,440)
        layout=QVBoxLayout(self)
        self.status=QLabel("Source: Met Office website. User-requested RSS headlines only; not an emergency alert service or all-clear assessment.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.region=QComboBox()
        self.region.addItems(list(REGIONS))
        layout.addWidget(self.region)
        self.fetch=QPushButton("Approve and retrieve warning feed")
        self.fetch.clicked.connect(self.collect)
        layout.addWidget(self.fetch)
        self.items=QTextBrowser()
        self.items.setOpenLinks(False)
        self.items.setOpenExternalLinks(False)
        self.items.anchorClicked.connect(self.open_source)
        layout.addWidget(self.items,1)
        official=QPushButton("Open official Met Office weather warnings")
        official.clicked.connect(lambda:self.open_source(QUrl(WARNINGS)))
        layout.addWidget(official)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.setInterval(200)

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled. Enable them in Settings before retrieving Met Office RSS.")
            return
        if self.last_request is not None and time.monotonic()-self.last_request<60:
            self.status.setText("Allow 60 seconds between RSS requests.")
            return
        region=self.region.currentText()
        if QMessageBox.question(self,"Approve Met Office request",f"Retrieve the public {region} RSS warning feed? Only the selected region is sent.")!=QMessageBox.StandardButton.Yes:return
        self.last_request=time.monotonic()
        self.items.clear()
        self.status.setText("Requesting Met Office website RSS…")
        self.region.setEnabled(False)
        self.fetch.setEnabled(False)
        self.future=self.runtime.tasks.submit(self.client.fetch,region,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            result=self.future.result()
            self.items.setHtml("<p>Source: Met Office website · read the official full warning via each link.</p>"+"".join(
                f'<p><a href="{html.escape(official_link(entry.url),quote=True)}">{html.escape(entry.title)}</a></p>' for entry in result.entries))
            self.status.setText(f"{result.region} · retrieved {result.retrieved_at} · {len(result.entries)} RSS entries (not an active-warning count). An empty feed is not an all-clear. Check the official service.")
        except Exception:
            self.items.clear()
            self.status.setText("Met Office RSS unavailable. No warning status inferred; check the official service.")
        self.future=None
        self.timer.stop()
        self.fetch.setEnabled(True)
        self.region.setEnabled(True)

    def open_source(self,url):
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled.")
            return
        try:link=official_link(url.toString())
        except ValueError:return
        QDesktopServices.openUrl(QUrl(link))

    def done(self,result):
        self.timer.stop()
        super().done(result)
