"""Local defensive catalog filtering; no scan, exploit or target collection."""
import time
from PySide6.QtCore import Qt,QTimer,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QLabel,QLineEdit,QPushButton,
                               QListWidget,QMessageBox,QPlainTextEdit)
from .cyber_catalog import CyberCatalogClient,filter_catalog,SOURCE


class CyberCatalogDialog(QDialog):
    def __init__(self,runtime,parent=None,client=None):
        super().__init__(parent)
        self.runtime=runtime
        self.client=client or CyberCatalogClient()
        self.future=self.snapshot=self.last_request=None
        self.visible_entries=()
        self.setWindowTitle("ARGUS · Defensive vulnerability catalogue")
        self.resize(850,650)
        layout=QVBoxLayout(self)
        self.status=QLabel("Retrieve the official CISA KEV catalogue, then search locally by CVE, vendor or product. No device or network scan.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.fetch=QPushButton("Retrieve public CISA catalogue")
        self.fetch.clicked.connect(self.collect)
        layout.addWidget(self.fetch)
        self.query=QLineEdit()
        self.query.setPlaceholderText("Filter loaded entries: CVE, vendor, product")
        self.query.setMaxLength(120)
        self.query.textChanged.connect(self.render)
        layout.addWidget(self.query)
        self.count=QLabel("No catalogue loaded")
        layout.addWidget(self.count)
        self.rows=QListWidget()
        self.rows.currentRowChanged.connect(self.select)
        layout.addWidget(self.rows,1)
        self.detail=QPlainTextEdit()
        self.detail.setReadOnly(True)
        self.detail.setPlaceholderText("Select an entry to review CISA remediation guidance.")
        layout.addWidget(self.detail,1)
        source=QPushButton("Open official CISA catalogue")
        source.clicked.connect(self.open_source)
        layout.addWidget(source)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def open_source(self):
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        QDesktopServices.openUrl(QUrl("https://www.cisa.gov/known-exploited-vulnerabilities-catalog"))

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        if self.last_request is not None and time.monotonic()-self.last_request<60:
            self.status.setText("Allow 60 seconds between catalogue requests.")
            return
        if QMessageBox.question(self,"Approve public catalogue request","Retrieve the public CISA catalogue? Search terms remain local; no device information is sent.",
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        self.last_request=time.monotonic()
        self.snapshot=None
        self.render()
        self.fetch.setEnabled(False)
        self.status.setText("Retrieving catalogue…")
        self.future=self.runtime.tasks.submit(self.client.details,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            self.snapshot=self.future.result()
            self.status.setText(f"{self.snapshot.quality}\nReleased: {self.snapshot.provider_at} · retrieved: {self.snapshot.retrieved_at}")
        except Exception:
            self.snapshot=None
            self.status.setText("CISA catalogue unavailable. No entries inferred.")
        self.future=None
        self.timer.stop()
        self.fetch.setEnabled(True)
        self.render()

    def render(self,*_):
        if not hasattr(self,"rows"):return
        self.rows.clear()
        self.detail.clear()
        entries=filter_catalog(self.snapshot,self.query.text()) if self.snapshot else ()
        self.visible_entries=entries[:200]
        for row in self.visible_entries:
            self.rows.addItem(f"{row.ident} · {row.vendor} · {row.product}")
        self.count.setText(f"{len(entries)} matching · showing {len(self.visible_entries)} (newest additions first)" if self.snapshot else "No catalogue loaded")

    def select(self,index):
        if not hasattr(self,"detail"):return
        if not 0<=index<len(self.visible_entries):
            self.detail.clear()
            return
        row=self.visible_entries[index]
        self.detail.setPlainText(f"{row.ident}\nVendor: {row.vendor}\nProduct: {row.product}\nAdded: {row.added}\nCISA federal remediation due date: {row.due}\nKnown ransomware use: {row.ransomware}\n\nCISA required action: {row.remediation}\n\nSource: {SOURCE}\nCatalogue inclusion is not evidence of compromise or applicability to your own device. Verify affected versions and vendor guidance.")

    def done(self,result):
        self.timer.stop()
        self.snapshot=None
        self.visible_entries=()
        self.detail.clear()
        self.rows.clear()
        super().done(result)
