from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QPushButton,QTableWidget,QTableWidgetItem,QAbstractItemView,QFileDialog
from .anomalies import detect
from .forecast import load_series

class AnomalyDialog(QDialog):
    def __init__(self,runtime,parent=None):
        super().__init__(parent)
        self.runtime=runtime
        self.future=None
        self.setWindowTitle("Historical anomaly research")
        self.resize(760,480)
        layout=QVBoxLayout(self)
        self.status=QLabel("Select a chronological timestamp, feature, price CSV. Robust shocks use only 20 earlier observations; threshold |score| ≥ 3.5. Not a prediction, causal claim or trading signal.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.run=QPushButton("Analyze historical anomalies")
        self.run.clicked.connect(self.start)
        layout.addWidget(self.run)
        self.table=QTableWidget(0,5)
        self.table.setHorizontalHeaderLabels(["Timestamp","Metric","Observed","Prior median","Robust score"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table,1)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def start(self):
        if self.future is not None:return
        path,_=QFileDialog.getOpenFileName(self,"Select historical research CSV","","CSV (*.csv)")
        if not path:return
        self.run.setEnabled(False)
        self.status.setText("Examining strictly earlier trailing observations…")
        self.future=self.runtime.tasks.submit(lambda:detect(load_series(path)))
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            events,tested,undefined=self.future.result()
            displayed=events[-500:]
            self.table.setRowCount(len(displayed))
            for index,row in enumerate(displayed):
                formatted=(f"{row.observed:.3%}",f"{row.baseline:.3%}") if row.metric=="Realized return" else (f"{row.observed:.5g}",f"{row.baseline:.5g}")
                for col,value in enumerate((row.timestamp,row.metric,*formatted,f"{row.robust_score:.3f}")):
                    self.table.setItem(index,col,QTableWidgetItem(value))
            self.status.setText(f"{len(events)} descriptive shocks · {tested} scored observations · {undefined} undefined (zero/invalid dispersion). Showing {len(displayed)} most recent. Historical anomaly does not predict returns.")
        except Exception:
            self.table.setRowCount(0)
            self.status.setText("Analysis unavailable: require 22+ chronological rows and finite valid values.")
        self.future=None
        self.timer.stop()
        self.run.setEnabled(True)
