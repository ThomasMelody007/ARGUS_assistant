from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QMessageBox,
                               QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QAbstractItemView, QHeaderView)
from .trade_history import COUNTRIES, INDICATORS, TradeClient


class TradeHistoryDialog(QDialog):
    def __init__(self, runtime, parent=None, client=None):
        super().__init__(parent)
        self.runtime, self.client = runtime, client or TradeClient()
        self.future = None
        self.setWindowTitle("ARGUS · Supply-chain indicators")
        self.resize(700, 560)
        layout = QVBoxLayout(self)
        self.status = QLabel("Published annual trade and container throughput indicators, not live port congestion.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        options = QHBoxLayout()
        self.country, self.indicator = QComboBox(), QComboBox()
        self.country.setAccessibleName("Economy")
        self.indicator.setAccessibleName("Annual indicator")
        for code, name in COUNTRIES.items():
            self.country.addItem(name, code)
        for code, (name, unit, _) in INDICATORS.items():
            self.indicator.addItem(f"{name} ({unit})", code)
        options.addWidget(self.country)
        options.addWidget(self.indicator)
        layout.addLayout(options)
        self.fetch = QPushButton("Retrieve annual observations")
        self.fetch.clicked.connect(self.collect)
        layout.addWidget(self.fetch)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Year", "Reported observation", "Unit"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)
        caveat = QLabel("World Bank World Development Indicators · CC BY 4.0. "
                        "Data may be revised or delayed. TEU counts container handling, not unique shipments or "
                        "freight value; merchandise trade/GDP is not a disruption score. "
                        "Sources: data.worldbank.org/indicator/IS.SHP.GOOD.TU and TG.VAL.TOTL.GD.ZS.")
        caveat.setWordWrap(True)
        layout.addWidget(caveat)
        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def collect(self):
        if self.future is not None:
            return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        country, indicator = self.country.currentData(), self.indicator.currentData()
        if QMessageBox.question(self, "Approve public data lookup",
            f"Retrieve {INDICATORS[indicator][0]} for {COUNTRIES[country]} from World Bank? "
            "No personal data is sent.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        if not self.runtime.config.external_allowed():
            return
        self.table.setRowCount(0)
        self.status.setText("Retrieving published observations…")
        for widget in (self.country, self.indicator, self.fetch):
            widget.setEnabled(False)
        self.future = self.runtime.tasks.submit(self.client.fetch, country, indicator, approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():
            return
        try:
            series = self.future.result()
            name, unit, source = INDICATORS[series.indicator]
            latest = series.observations[-1]
            delta = series.difference()
            change_unit = "percentage points" if unit == "% of GDP" else unit
            change = "unavailable" if delta is None else f"{delta:+,.2f} {change_unit}"
            self.status.setText(f"{COUNTRIES[series.country]} · {name} · {source}\n"
                                f"Latest: {latest.year} — {latest.value:,.2f} {unit} · prior-year difference {change}\n"
                                f"Missing years: {series.missing}/10 ({series.first_year}–{series.last_year}) · retrieved {series.retrieved_at}")
            self.table.setRowCount(len(series.observations))
            for index, row in enumerate(reversed(series.observations)):
                for col, value in enumerate((str(row.year), f"{row.value:,.2f}", unit)):
                    self.table.setItem(index, col, QTableWidgetItem(value))
        except Exception:
            self.status.setText("Published indicator unavailable or response incomplete. No substitute observations.")
        finally:
            self.future = None
            self.timer.stop()
            for widget in (self.country, self.indicator, self.fetch):
                widget.setEnabled(True)

    def done(self, result):
        self.timer.stop()
        if self.future is not None:
            self.future.cancel()
        self.future = None
        super().done(result)
