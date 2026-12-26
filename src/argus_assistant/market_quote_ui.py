from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QPushButton
from PySide6.QtCore import QTimer
from .market_quotes import MarketClient


class MarketQuoteDialog(QDialog):
    def __init__(self,runtime,portfolio,holding,parent=None):
        super().__init__(parent)
        self.runtime=runtime
        self.portfolio=portfolio
        self.holding=holding
        self.future=None
        self.quote=None
        self.setWindowTitle("Public cryptocurrency price")
        layout=QVBoxLayout(self)
        self.status=QLabel(f"Coinbase Exchange · {holding['symbol']}-{holding['currency']}\nThis sends only the public trading pair; no account, quantity or personal financial records. The last-trade snapshot is not an executable quote.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.fetch_button=QPushButton("Fetch public last-trade price")
        self.fetch_button.clicked.connect(self.fetch)
        layout.addWidget(self.fetch_button)
        self.apply_button=QPushButton("Save snapshot as recorded valuation price")
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self.apply)
        layout.addWidget(self.apply_button)
        cancel=QPushButton("Close")
        cancel.clicked.connect(self.reject)
        layout.addWidget(cancel)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(250)

    def fetch(self):
        if self.future is not None:
            return
        if not self.runtime.config.external_allowed():
            self.status.setText("External requests are disabled in Settings.")
            return
        self.quote=None
        self.apply_button.setEnabled(False)
        self.fetch_button.setEnabled(False)
        self.status.setText("Requesting public Coinbase Exchange last trade…")
        self.future=self.runtime.tasks.submit(MarketClient().fetch,self.holding["symbol"],self.holding["currency"],approved=True)

    def poll(self):
        if self.future is not None and self.future.done():
            try:
                self.quote=self.future.result()
                fresh=self.quote.fresh()
                self.status.setText(f"{self.quote.symbol}-{self.quote.currency} · {self.quote.price}\nLast trade UTC: {self.quote.market_at.isoformat()}\nRetrieved UTC: {self.quote.fetched_at.isoformat()}\n"
                                    +("Fresh snapshot, not an executable order." if fresh else "Stale or clock mismatch: cannot save."))
            except Exception:
                self.quote=None
                self.status.setText("Public price unavailable or invalid; existing valuation unchanged.")
            self.future=None
            self.fetch_button.setEnabled(True)
        self.apply_button.setEnabled(self.quote is not None and self.quote.fresh())

    def apply(self):
        if self.quote is None or not self.quote.fresh():
            self.status.setText("Current quote unavailable or stale. Fetch again.")
            return
        try:
            self.portfolio.apply_quote(self.holding["id"],self.quote)
            self.accept()
        except Exception:
            self.status.setText("Quote could not be saved. Holding changed, unavailable or quote expired.")
