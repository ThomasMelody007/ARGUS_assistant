from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QPushButton,QFileDialog
from PySide6.QtCore import QTimer
from .market_quotes import MarketClient,fetch_hourly_history,export_hourly_prices


class MarketQuoteDialog(QDialog):
    def __init__(self,runtime,portfolio,holding,parent=None):
        super().__init__(parent)
        self.runtime=runtime
        self.portfolio=portfolio
        self.holding=holding
        self.future=None
        self.quote=None
        self.history_future=None
        self.history_rows=None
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
        self.history_button=QPushButton("Fetch previous seven days of completed hourly closes")
        self.history_button.clicked.connect(self.fetch_history)
        layout.addWidget(self.history_button)
        self.export_button=QPushButton("Export historical prices to new CSV")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_history)
        layout.addWidget(self.export_button)
        cancel=QPushButton("Close")
        cancel.clicked.connect(self.reject)
        layout.addWidget(cancel)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(250)

    def fetch(self):
        if self.future is not None or self.history_future is not None:
            return
        if not self.runtime.config.external_allowed():
            self.status.setText("External requests are disabled in Settings.")
            return
        self.quote=None
        self.apply_button.setEnabled(False)
        self.fetch_button.setEnabled(False)
        self.history_button.setEnabled(False)
        self.status.setText("Requesting public Coinbase Exchange last trade…")
        self.future=self.runtime.tasks.submit(MarketClient().fetch,self.holding["symbol"],self.holding["currency"],approved=True)

    def fetch_history(self):
        if self.history_future is not None or self.future is not None:
            return
        if not self.runtime.config.external_allowed():
            self.status.setText("External requests are disabled in Settings.")
            return
        self.history_rows=None
        self.export_button.setEnabled(False)
        self.history_button.setEnabled(False)
        self.fetch_button.setEnabled(False)
        self.status.setText("Requesting completed hourly prices for the selected public pair…")
        self.history_future=self.runtime.tasks.submit(fetch_hourly_history,self.holding["symbol"],self.holding["currency"],approved=True)

    def export_history(self):
        if not self.history_rows:
            return
        path,_=QFileDialog.getSaveFileName(self,"Save new historical price CSV","","CSV (*.csv)")
        if not path:
            return
        try:
            export_hourly_prices(path,self.history_rows)
            self.status.setText(f"Exported {len(self.history_rows)} completed hourly closes. Gaps not imputed; use the CSV for historical research alignment.")
        except FileExistsError:
            self.status.setText("Destination already exists; choose a new file.")
        except Exception:
            self.status.setText("Historical price export failed.")

    def poll(self):
        if self.history_future is not None and self.history_future.done():
            try:
                self.history_rows=self.history_future.result()
                self.status.setText(f"Retrieved {len(self.history_rows)} completed hourly candles (up to 168). Missing hours are not fabricated; published historical data may be revised.")
                self.export_button.setEnabled(True)
            except Exception:
                self.status.setText("Public historical prices unavailable.")
            self.history_future=None
            self.history_button.setEnabled(True)
            self.fetch_button.setEnabled(True)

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
            self.history_button.setEnabled(True)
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
