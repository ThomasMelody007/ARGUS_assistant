from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit,
                               QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QAbstractItemView)
from .exchange_rates import ExchangeRateClient


class ExchangeRatesDialog(QDialog):
    def __init__(self, runtime, parent=None, client=None):
        super().__init__(parent)
        self.runtime = runtime
        self.client = client or ExchangeRateClient()
        self.future = self.history = None
        self.setWindowTitle("ARGUS · ECB reference exchange rates")
        self.resize(720, 560)
        layout = QVBoxLayout(self)
        self.status = QLabel("Retrieve official published ECB rates for the last 90 days. No amount or personal financial data is sent.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        row = QHBoxLayout()
        self.fetch = QPushButton("Retrieve reference rates")
        self.fetch.clicked.connect(self.collect)
        row.addWidget(self.fetch)
        self.days = QComboBox()
        self.days.setAccessibleName("ECB publication date")
        row.addWidget(self.days, 1)
        layout.addLayout(row)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Currency", "Units per EUR"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table, 1)
        convert = QHBoxLayout()
        self.amount = QLineEdit("100")
        self.amount.setAccessibleName("Local amount to convert")
        self.amount.setMaxLength(20)
        self.source = QComboBox()
        self.source.setAccessibleName("From currency")
        self.target = QComboBox()
        self.target.setAccessibleName("To currency")
        convert.addWidget(self.amount)
        convert.addWidget(self.source)
        convert.addWidget(QLabel("to"))
        convert.addWidget(self.target)
        layout.addLayout(convert)
        self.result = QLabel("No loaded rates")
        self.result.setTextFormat(Qt.TextFormat.PlainText)
        self.result.setWordWrap(True)
        layout.addWidget(self.result)
        note = QLabel("Source: European Central Bank · published reference rates, not live quotes or executable FX prices. "
                      "No fees, spread or transfer; no changes to ledger or portfolio.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.days.currentIndexChanged.connect(self.render)
        self.source.currentIndexChanged.connect(self.calculate)
        self.target.currentIndexChanged.connect(self.calculate)
        self.amount.textChanged.connect(self.calculate)
        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def collect(self):
        if self.future is not None:
            return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        if QMessageBox.question(self, "Approve ECB lookup", "Retrieve published ECB reference-rate history?",
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        if not self.runtime.config.external_allowed():
            return
        self.history = None
        self.days.clear()
        self.render()
        self.fetch.setEnabled(False)
        self.status.setText("Retrieving ECB history…")
        self.future = self.runtime.tasks.submit(self.client.fetch, approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():
            return
        try:
            self.history = self.future.result()
            self.days.addItems([day.day for day in self.history.days])
            self.status.setText(f"{len(self.history.days)} published days · latest {self.history.days[0].day} · "
                                f"retrieved {self.history.retrieved_at}. Weekends and holidays may be absent.")
            self.render()
        except Exception:
            self.status.setText("ECB reference rates unavailable; no substitute values.")
        self.future = None
        self.timer.stop()
        self.fetch.setEnabled(True)

    def render(self, *_):
        self.table.setRowCount(0)
        source, target = self.source.currentText(), self.target.currentText()
        self.source.blockSignals(True)
        self.target.blockSignals(True)
        self.source.clear()
        self.target.clear()
        index = self.days.currentIndex()
        if self.history is not None and 0 <= index < len(self.history.days):
            day = self.history.days[index]
            self.table.setRowCount(len(day.rates))
            for i, (code, rate) in enumerate(day.rates):
                self.table.setItem(i, 0, QTableWidgetItem(code))
                self.table.setItem(i, 1, QTableWidgetItem(str(rate)))
                self.source.addItem(code)
                self.target.addItem(code)
            self.source.setCurrentText(source if source in dict(day.rates) else "GBP")
            self.target.setCurrentText(target if target in dict(day.rates) else "USD")
        self.source.blockSignals(False)
        self.target.blockSignals(False)
        self.calculate()

    def calculate(self, *_):
        index = self.days.currentIndex()
        if self.history is None or not 0 <= index < len(self.history.days):
            self.result.setText("No loaded rates")
            return
        day = self.history.days[index]
        try:
            source, target = self.source.currentText(), self.target.currentText()
            converted = day.convert(self.amount.text().strip(), source, target)
            self.result.setText(f"Approximate {target} {converted:,.4f} · reference date {day.day} · "
                                f"1 {source} = {day.cross_rate(source, target):.8g} {target}")
        except ValueError as exc:
            self.result.setText(str(exc))

    def done(self, result):
        self.timer.stop()
        if self.future is not None:
            self.future.cancel()
        self.future = self.history = None
        self.amount.clear()
        self.days.clear()
        super().done(result)
