import time
from PySide6.QtCore import QTimer,QUrl,Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog,QLabel,QLineEdit,QListWidget,QMessageBox,
                               QPushButton,QVBoxLayout)
from .sec_filings import SecClient,cik_id,contact_header,FORMS


class SecFilingsDialog(QDialog):
    def __init__(self,runtime,parent=None,client=None):
        super().__init__(parent)
        self.runtime,self.client=runtime,client or SecClient()
        self.future=self.last_request=None
        self.filings=()
        self.setWindowTitle("ARGUS · SEC company disclosures")
        self.resize(680,480)
        layout=QVBoxLayout(self)
        self.status=QLabel("Read recent official SEC filing metadata for your selected issuer. Not price predictions or recommendations. A contact email is sent to SEC for fair-access identification; it is not saved.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.cik=QLineEdit()
        self.cik.setPlaceholderText("Company CIK (find it on SEC EDGAR)")
        layout.addWidget(self.cik)
        self.contact=QLineEdit()
        self.contact.setPlaceholderText("Contact email for SEC request only")
        layout.addWidget(self.contact)
        self.fetch=QPushButton("Approve and retrieve SEC filings")
        self.fetch.clicked.connect(self.collect)
        layout.addWidget(self.fetch)
        self.rows=QListWidget()
        layout.addWidget(self.rows,1)
        self.open=QPushButton("Open selected official filing index")
        self.open.setEnabled(False)
        self.open.clicked.connect(self.open_filing)
        self.rows.currentRowChanged.connect(lambda row:self.open.setEnabled(row>=0))
        layout.addWidget(self.open)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        if self.last_request is not None and time.monotonic()-self.last_request<60:
            self.status.setText("Allow 60 seconds between SEC requests.")
            return
        try:
            cik=cik_id(self.cik.text())
            contact=self.contact.text().strip()
            contact_header(contact)
        except ValueError as exc:
            self.status.setText(str(exc));return
        if QMessageBox.question(self,"Approve SEC lookup",f"Request issuer CIK {cik} from data.sec.gov using the entered contact email in the User-Agent? No balance, holdings or account records are sent.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        self.contact.clear()
        self.rows.clear()
        self.filings=()
        self.last_request=time.monotonic()
        self.fetch.setEnabled(False)
        self.status.setText("Retrieving official filing metadata…")
        self.future=self.runtime.tasks.submit(self.client.fetch,cik,contact,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            result=self.future.result()
            self.filings=result.rows
            for row in self.filings:
                self.rows.addItem(f"{row.filing_date} · {row.form} · {FORMS[row.form.removesuffix('/A')]}")
            self.status.setText(f"{result.name} · CIK {result.cik} · {len(result.rows)} relevant recent filings · retrieved {result.retrieved_at}. Filing dates as reported; no document content or market interpretation.")
        except Exception:
            self.status.setText("SEC filings unavailable. Check CIK, contact and network access.")
        self.future=None
        self.timer.stop()
        self.fetch.setEnabled(True)

    def open_filing(self):
        row=self.rows.currentRow()
        if self.runtime.config.external_allowed() and 0<=row<len(self.filings):
            QDesktopServices.openUrl(QUrl(self.filings[row].url))

    def done(self,result):
        self.contact.clear()
        self.timer.stop()
        super().done(result)
