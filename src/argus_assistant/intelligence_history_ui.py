from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QComboBox,QTableWidget,QTableWidgetItem,QAbstractItemView
from .osiris import ObservationStore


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
