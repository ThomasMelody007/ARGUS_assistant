from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QLineEdit,QPushButton,QMessageBox
from PySide6.QtCore import QTimer,Qt
from .equity_quotes import EquityClient

class EquityQuoteDialog(QDialog):
    def __init__(self,runtime,portfolio,holding,parent=None):
        super().__init__(parent)
        self.runtime=runtime
        self.portfolio=portfolio
        self.holding=holding
        self.quote=None
        self.future=None
        self.setWindowTitle("End-of-day US equity quote")
        layout=QVBoxLayout(self)
        self.status=QLabel(f"Alpha Vantage · {holding['symbol']} · US USD equities/ETFs only. Two lookups verify instrument identity and fetch the latest trading-day price. Not a live trade quote.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.key=QLineEdit()
        self.key.setMaxLength(128)
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.key.setPlaceholderText("Your registered Alpha Vantage API key")
        layout.addWidget(self.key)
        self.fetch=QPushButton("Approve instrument and quote lookup")
        self.fetch.clicked.connect(self.collect)
        layout.addWidget(self.fetch)
        self.save=QPushButton("Confirm recorded end-of-day valuation")
        self.save.setEnabled(False)
        self.save.clicked.connect(self.apply)
        layout.addWidget(self.save)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        key=self.key.text().strip()
        if not key:
            self.status.setText("Register an Alpha Vantage API key first.")
            return
        if QMessageBox.question(self,"Approve quote lookup",f"Use up to two Alpha Vantage API requests for {self.holding['symbol']}? Your key and symbol only are sent; no holdings, quantities or cost basis.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        if not self.runtime.config.external_allowed():return
        self.key.clear()
        self.quote=None
        self.fetch.setEnabled(False)
        self.save.setEnabled(False)
        self.status.setText("Checking instrument and end-of-day quote…")
        self.future=self.runtime.tasks.submit(EquityClient().fetch,self.holding["symbol"],key,True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            self.quote=self.future.result()
            q=self.quote
            self.status.setText(f"{q.symbol} · {q.currency} {q.price} · {q.instrument}\nTrading day: {q.trading_day.isoformat()} (exact quote time unavailable)\nRetrieved: {q.fetched_at.isoformat()}\nNot continuously updated. Confirm instrument before saving.")
            self.save.setEnabled(q.fresh())
        except Exception:
            self.status.setText("Quote or exact US instrument unavailable. Check API quota, key and symbol. Existing valuation unchanged.")
        self.future=None
        self.timer.stop()
        self.fetch.setEnabled(True)

    def apply(self):
        if self.quote is None or not self.quote.fresh():return
        if QMessageBox.question(self,"Confirm valuation update","Record the displayed end-of-day price for the selected holding? No trade will be placed.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        try:
            self.portfolio.apply_equity_quote(self.holding["id"],self.quote,approved=True)
            self.accept()
        except Exception:self.status.setText("Cannot save: holding changed, instrument mismatch, older quote or stale snapshot.")
