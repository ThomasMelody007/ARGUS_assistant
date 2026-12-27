import time
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QComboBox,QPushButton,QTableWidget,QTableWidgetItem,QAbstractItemView
from .economic_data import EconomicClient,EconomicStore,SERIES,ATTRIBUTION

class EconomicDialog(QDialog):
    def __init__(self,runtime,parent=None):
        super().__init__(parent)
        self.runtime=runtime
        self.store=EconomicStore(runtime.config.root/"economics.db")
        self.future=None
        self.last={}
        self.setWindowTitle("UK economic intelligence")
        self.resize(760,480)
        layout=QVBoxLayout(self)
        self.status=QLabel("Current published releases only; cached historical revisions are not point-in-time backtest data.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        controls=QHBoxLayout()
        self.series=QComboBox()
        for key,(_,label,_,_) in SERIES.items():
            self.series.addItem(label,key)
        self.series.currentIndexChanged.connect(self.load)
        controls.addWidget(self.series,1)
        self.fetch=QPushButton("Collect official ONS release")
        self.fetch.clicked.connect(self.collect)
        controls.addWidget(self.fetch)
        layout.addLayout(controls)
        self.table=QTableWidget(0,5)
        self.table.setHorizontalHeaderLabels(["Period","Value (%)","Release (UTC)","Retrieved (UTC)","Source"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table,1)
        source=QLabel(ATTRIBUTION+" Published statistics may be revised; not live prices or forecasts.")
        source.setWordWrap(True)
        layout.addWidget(source)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)
        self.load()

    def render(self,rows):
        self.table.setRowCount(len(rows))
        for index,row in enumerate(rows):
            for col,value in enumerate((row.period,row.value,row.release_at,row.retrieved_at,"ONS")):
                item=QTableWidgetItem(value)
                item.setToolTip(row.source)
                self.table.setItem(index,col,item)
        self.table.resizeColumnsToContents()

    def load(self,*_):
        try:
            rows=self.store.latest_release(self.series.currentData())
            self.render(rows)
            self.status.setText(f"{len(rows)} stored published periods · retrieved {rows[0].retrieved_at} · not a live request." if rows else "No stored release. Collect official ONS data after enabling external providers.")
        except Exception:
            self.render([])
            self.status.setText("Stored release unavailable.")

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External providers are disabled in Settings.")
            return
        key=self.series.currentData()
        previous=self.last.get(key)
        if previous is not None and time.monotonic()-previous<60:
            self.status.setText("Allow at least 60 seconds between requests for the same series.")
            return
        self.last[key]=time.monotonic()
        self.fetch.setEnabled(False)
        self.series.setEnabled(False)
        self.status.setText("Requesting public ONS statistics. No personal data is sent.")
        def work():
            rows=EconomicClient().fetch(key,approved=True)
            self.store.append(rows)
            return rows
        self.future=self.runtime.tasks.submit(work)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            rows=self.future.result()
            self.render(list(reversed(rows)))
            self.status.setText(f"{len(rows)} published periods collected. Release {rows[-1].release_at}; data may be revised.")
        except Exception:
            self.load()
            self.status.setText("ONS collection unavailable. Any displayed rows are previously stored, not refreshed.")
        self.future=None
        self.timer.stop()
        self.fetch.setEnabled(True)
        self.series.setEnabled(True)

    def reject(self):
        if self.future is None:
            self.timer.stop()
            super().reject()

    def closeEvent(self,event):
        if self.future is not None:event.ignore()
        else:
            self.timer.stop()
            super().closeEvent(event)
