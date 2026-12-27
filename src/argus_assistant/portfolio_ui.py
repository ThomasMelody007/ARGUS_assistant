from PySide6.QtCore import Qt,QDate
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QComboBox,QDateEdit,QPushButton,QListWidget,QListWidgetItem,QPlainTextEdit,QMessageBox

class PortfolioTrackingPage(QWidget):
    def __init__(self,service,runtime=None):
        super().__init__()
        self.service=service
        self.runtime=runtime
        layout=QVBoxLayout(self)
        self.status=QLabel("Manual records only. Allocation excludes unpriced holdings; dividends are not included in unrealised P&L.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        form=QHBoxLayout()
        self.symbol=QLineEdit()
        self.symbol.setPlaceholderText("Symbol")
        self.kind=QComboBox()
        self.kind.addItems(["Stock","ETF","Fund","Crypto"])
        self.currency=QComboBox()
        self.currency.addItems(["GBP","USD","EUR"])
        for w in (self.symbol,self.kind,self.currency):
            form.addWidget(w)
        watch=QPushButton("Add watchlist symbol")
        watch.clicked.connect(self.watch)
        form.addWidget(watch)
        layout.addLayout(form)
        dividend=QHBoxLayout()
        self.day=QDateEdit(QDate.currentDate())
        self.day.setCalendarPopup(True)
        self.day.setDisplayFormat("yyyy-MM-dd")
        self.amount=QLineEdit()
        self.amount.setPlaceholderText("Total dividend paid")
        dividend.addWidget(self.day)
        dividend.addWidget(self.amount)
        add=QPushButton("Record dividend")
        add.clicked.connect(self.dividend)
        dividend.addWidget(add)
        layout.addLayout(dividend)
        self.records=QListWidget()
        layout.addWidget(self.records,1)
        remove=QPushButton("Remove selected watchlist/dividend record")
        remove.clicked.connect(self.remove)
        layout.addWidget(remove)
        refresh=QPushButton("Load watchlist, dividends and allocation")
        refresh.clicked.connect(self.refresh)
        layout.addWidget(refresh)
        chart=QPushButton("View asset allocation chart")
        chart.clicked.connect(self.show_allocation)
        layout.addWidget(chart)
        history=QPushButton("Recorded portfolio valuation history")
        history.clicked.connect(self.show_history)
        layout.addWidget(history)
        if runtime is not None:
            sec=QPushButton("Official company filings (SEC)")
            sec.clicked.connect(self.open_filings)
            layout.addWidget(sec)
        self.allocation=QPlainTextEdit()
        self.allocation.setReadOnly(True)
        layout.addWidget(self.allocation,1)

    def open_filings(self):
        from .sec_filings_ui import SecFilingsDialog
        dialog=SecFilingsDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def watch(self):
        try:
            self.service().watch(self.symbol.text(),self.kind.currentText(),self.currency.currentText())
            self.refresh()
        except Exception:
            self.status.setText("Unable to save watchlist record.")

    def dividend(self):
        try:
            self.service().record_dividend(self.symbol.text(),self.currency.currentText(),self.day.date().toString("yyyy-MM-dd"),self.amount.text())
            self.refresh()
        except Exception:
            self.status.setText("Unable to save dividend. Enter symbol, currency and amount.")

    def refresh(self):
        try:
            portfolio=self.service()
            self.records.clear()
            for record in portfolio.watchlist():
                item=QListWidgetItem(f"Watch · {record['symbol']} · {record['kind']} · {record['currency']}")
                item.setData(Qt.ItemDataRole.UserRole,record["id"])
                self.records.addItem(item)
            for record in portfolio.dividends():
                item=QListWidgetItem(f"Dividend · {record['date']} · {record['symbol']} · {record['currency']} {record['amount']}")
                item.setData(Qt.ItemDataRole.UserRole,record["id"])
                self.records.addItem(item)
            lines=["Priced holding allocation · within each currency"]
            lines.extend(f"{r['currency']} · {r['symbol']}  {r['percent']:.1f}%  {r['value']:,.2f}" for r in portfolio.allocation())
            lines.append("\nRecorded price history")
            for h in portfolio.holdings():
                for previous in h.get("price_history",[])[-5:]:
                    lines.append(f"{h['symbol']} · {previous['at']} · {previous.get('source','Manual entry')} · {h['currency']} {previous['price']}")
            self.allocation.setPlainText("\n".join(lines))
            self.status.setText("Manual investment tracking records loaded.")
        except Exception:
            self.status.setText("Encrypted portfolio unavailable.")

    def remove(self):
        current=self.records.currentItem()
        if current and QMessageBox.question(self,"Remove record","Remove selected watchlist or dividend record?")==QMessageBox.StandardButton.Yes:
            try:
                self.service().remove(current.data(Qt.ItemDataRole.UserRole))
                self.refresh()
            except Exception:
                self.status.setText("Record could not be removed.")

    def show_allocation(self):
        from .portfolio_allocation_ui import AllocationDialog
        try:
            portfolio=self.service()
        except Exception:
            self.status.setText("Encrypted portfolio unavailable.")
            return
        dialog=AllocationDialog(portfolio,self)
        dialog.exec()
        dialog.deleteLater()

    def show_history(self):
        from .portfolio_history_ui import PortfolioHistoryDialog
        try:
            portfolio=self.service()
        except Exception:
            self.status.setText("Encrypted portfolio unavailable.")
            return
        dialog=PortfolioHistoryDialog(portfolio,self)
        dialog.exec()
        dialog.deleteLater()
