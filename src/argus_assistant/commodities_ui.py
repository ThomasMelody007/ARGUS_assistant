from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QComboBox,QDialog,QLabel,QMessageBox,QPushButton,QTableWidget,QTableWidgetItem,QVBoxLayout,QAbstractItemView,QHeaderView
from .commodities import ATTRIBUTION,CommodityClient


class CommodityDialog(QDialog):
    def __init__(self,runtime,parent=None,client=None):
        super().__init__(parent)
        self.runtime=runtime
        self.client=client or CommodityClient()
        self.preview=self.future=None
        self.setWindowTitle("ARGUS · World Bank monthly commodity prices")
        self.resize(760,640)
        layout=QVBoxLayout(self)
        self.status=QLabel("Retrieve the official World Bank monthly Pink Sheet workbook. Historical observations, not executable prices.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.fetch=QPushButton("Retrieve monthly commodity history")
        self.fetch.clicked.connect(self.collect)
        layout.addWidget(self.fetch)
        self.choice=QComboBox()
        self.choice.setAccessibleName("Published commodity series")
        self.choice.currentIndexChanged.connect(self.render)
        layout.addWidget(self.choice)
        self.metrics=QLabel("No source data retrieved")
        self.metrics.setWordWrap(True)
        self.metrics.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.metrics)
        self.table=QTableWidget(0,3)
        self.table.setHorizontalHeaderLabels(["Period","Reported price","Unit"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table,1)
        note=QLabel(ATTRIBUTION+"\nValues may be delayed, revised, missing or originate from partner data providers. Compare published monthly observations only; not trade or forecast signals.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        if QMessageBox.question(self,"Approve World Bank lookup","Retrieve public monthly commodity data? No personal information or portfolio records are sent.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        if not self.runtime.config.external_allowed():return
        self.preview=None
        self.choice.clear()
        self.render()
        self.status.setText("Retrieving published workbook…")
        self.fetch.setEnabled(False)
        self.future=self.runtime.tasks.submit(self.client.fetch,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            self.preview=self.future.result()
            self.choice.addItems([series.name for series in self.preview.series])
            self.status.setText(f"{len(self.preview.series)} recognised series · retrieved {self.preview.retrieved_at}.")
            self.render()
        except Exception:
            self.status.setText("World Bank workbook unavailable or schema unsupported; no substitute prices.")
        self.future=None
        self.timer.stop()
        self.fetch.setEnabled(True)

    def render(self,*_):
        self.table.setRowCount(0)
        index=self.choice.currentIndex()
        if self.preview is None or not 0<=index<len(self.preview.series):
            self.metrics.setText("No source data retrieved")
            return
        series=self.preview.series[index]
        latest=series.prices[-1]
        def change(months):
            value=series.change(months)
            return "unavailable" if value is None else f"{value:+.2f}%"
        self.metrics.setText(f"{series.name} · {latest.value:,.2f} {series.unit} · {latest.period}\n"
                             f"Month-on-month {change(1)} · year-on-year {change(12)} · {series.missing} of 24 periods missing")
        self.table.setRowCount(len(series.prices))
        for index,row in enumerate(reversed(series.prices)):
            for col,text in enumerate((row.period,str(row.value),series.unit)):
                self.table.setItem(index,col,QTableWidgetItem(text))

    def done(self,result):
        self.timer.stop()
        if self.future is not None:self.future.cancel()
        self.future=self.preview=None
        super().done(result)
