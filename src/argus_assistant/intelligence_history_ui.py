from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QComboBox,QTableWidget,QTableWidgetItem,QAbstractItemView,QSpinBox,QFileDialog
from .osiris import ObservationStore
from .research_alignment import load_prices,align_prices,export_aligned


class IntelligenceHistoryPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.store=ObservationStore(runtime.config.root/"osiris.db")
        self.sources=[]
        layout=QVBoxLayout(self)
        self.status=QLabel("Browse locally stored aggregate snapshots by source. No external requests; observations are not continuous coverage or real-time alerts.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        refresh=QPushButton("Load stored observation sources")
        refresh.clicked.connect(self.refresh)
        layout.addWidget(refresh)
        self.metric=QComboBox()
        self.metric.currentIndexChanged.connect(self.show_history)
        layout.addWidget(self.metric)
        self.table=QTableWidget(0,4)
        self.table.setHorizontalHeaderLabels(["Collected (UTC)","Count","Provider time","Quality"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table,1)
        layout.addWidget(QLabel("Create historical research CSV from supplied timestamp/price data; only counts already collected by each price timestamp are matched."))
        self.lag=QSpinBox()
        self.lag.setRange(1,1440)
        self.lag.setValue(60)
        self.lag.setSuffix(" min maximum collection lag")
        layout.addWidget(self.lag)
        export=QPushButton("Align price CSV and export research dataset")
        export.clicked.connect(self.export)
        layout.addWidget(export)

    def refresh(self):
        self.metric.blockSignals(True)
        self.metric.clear()
        self.sources=[]
        self.table.setRowCount(0)
        try:
            rows=self.store.latest(100)
            for row in rows:
                self.sources.append((row.metric,row.source))
                self.metric.addItem(f"{row.metric} · {row.source}")
            self.status.setText("Choose a stored metric and source; showing up to 100 recent observations." if rows else "No stored observations. Collect public intelligence data first.")
        except Exception:
            self.status.setText("Stored intelligence history unavailable.")
        finally:
            self.metric.blockSignals(False)
        self.show_history()

    def show_history(self,*_):
        self.table.setRowCount(0)
        index=self.metric.currentIndex()
        if not 0<=index<len(self.sources):
            return
        selected=self.sources[index]
        try:
            rows=self.store.history(selected[0],source=selected[1])
            self.table.setRowCount(len(rows))
            for i,row in enumerate(rows):
                for col,value in enumerate((row.retrieved_at,str(row.count),row.provider_at or "Unavailable",row.quality)):
                    self.table.setItem(i,col,QTableWidgetItem(value))
        except Exception:
            self.status.setText("Stored intelligence history unavailable.")


    def export(self):
        index=self.metric.currentIndex()
        if not 0<=index<len(self.sources):
            self.status.setText("Select a recorded metric and source first.")
            return
        source_path,_=QFileDialog.getOpenFileName(self,"Select price CSV (timestamp, price)","","CSV (*.csv)")
        if not source_path:
            return
        try:
            prices=load_prices(source_path)
            metric,source=self.sources[index]
            observations=self.store.history(metric,limit=10000,source=source)
            rows=align_prices(prices,observations,self.lag.value())
            if not rows:
                self.status.setText("No matching prior observations within the selected lag. Nothing exported.")
                return
            path,_=QFileDialog.getSaveFileName(self,"Save new research CSV (existing files not overwritten)","","CSV (*.csv)")
            if not path:
                return
            export_aligned(path,rows)
            self.status.setText(f"Exported {len(rows)} of {len(prices)} matching prices. Unmatched rows excluded. Benchmark requires at least 31 aligned rows; location/coverage and price provenance remain unverified.")
        except FileExistsError:
            self.status.setText("Output file already exists. Choose a new filename; original preserved.")
        except Exception:
            self.status.setText("Dataset alignment failed. Check timestamps, numeric prices and observation availability.")
