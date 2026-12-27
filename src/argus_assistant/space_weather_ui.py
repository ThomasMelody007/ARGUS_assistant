import time
from PySide6.QtCore import Qt,QTimer,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QPushButton,QTableWidget,QTableWidgetItem,QAbstractItemView,QMessageBox
from .space_weather import SpaceWeatherClient,PRODUCT

class SpaceWeatherDialog(QDialog):
    def __init__(self,runtime,parent=None,client=None):
        super().__init__(parent)
        self.runtime=runtime
        self.client=client or SpaceWeatherClient()
        self.future=None
        self.last_request=None
        self.setWindowTitle("Space weather · NOAA SWPC")
        self.resize(600,450)
        layout=QVBoxLayout(self)
        self.status=QLabel("NOAA Space Weather Prediction Center · observed three-hour planetary Kp estimates (0–9). Not a forecast or local impact prediction.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.fetch=QPushButton("Approve and retrieve published Kp readings")
        self.fetch.clicked.connect(self.collect)
        layout.addWidget(self.fetch)
        self.table=QTableWidget(0,3)
        self.table.setHorizontalHeaderLabels(["Period time (UTC)","Kp estimate","Station count"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table,1)
        official=QPushButton("Open official NOAA planetary K-index")
        official.clicked.connect(self.open_source)
        layout.addWidget(official)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        if self.last_request is not None and time.monotonic()-self.last_request<60:
            self.status.setText("Allow 60 seconds between NOAA requests.")
            return
        if QMessageBox.question(self,"Approve public NOAA request","Retrieve the fixed NOAA SWPC public Kp endpoint? No personal data or location is sent.")!=QMessageBox.StandardButton.Yes:return
        self.last_request=time.monotonic()
        self.table.setRowCount(0)
        self.status.setText("Requesting NOAA SWPC public data…")
        self.fetch.setEnabled(False)
        self.future=self.runtime.tasks.submit(self.client.fetch,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            result=self.future.result()
            rows=list(reversed(result.readings))
            self.table.setRowCount(len(rows))
            for i,row in enumerate(rows):
                for j,value in enumerate((row.period_at,f"{row.kp:.2f}",str(row.stations))):
                    self.table.setItem(i,j,QTableWidgetItem(value))
            self.status.setText(f"NOAA SWPC · Kp {rows[0].kp:.2f} at {rows[0].period_at} · {result.quality} · retrieved {result.retrieved_at}. Published estimate; no local impact inferred.")
        except Exception:
            self.table.setRowCount(0)
            self.status.setText("NOAA SWPC unavailable. No space-weather status inferred.")
        self.future=None
        self.timer.stop()
        self.fetch.setEnabled(True)

    def open_source(self):
        if self.runtime.config.external_allowed():QDesktopServices.openUrl(QUrl(PRODUCT))
        else:self.status.setText("External connections disabled in Settings.")

    def done(self,result):
        self.timer.stop()
        super().done(result)
