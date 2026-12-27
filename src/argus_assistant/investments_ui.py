from datetime import date,datetime,timezone
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QComboBox,
    QPushButton,QTableWidget,QTableWidgetItem,QAbstractItemView,QMessageBox,QSpinBox)
from .investments import Portfolio, projection
from .security import Credentials
from .market_quote_ui import MarketQuoteDialog

class InvestmentsPage(QWidget):
    def __init__(self,runtime, context_callback=None):
        super().__init__()
        self.runtime=runtime
        self.context_callback=context_callback
        self.portfolio=None
        self.ids=[]
        layout=QVBoxLayout(self)
        self.status=QLabel("Manual portfolio · no live price or brokerage connection")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        refresh=QPushButton("Load encrypted portfolio")
        refresh.clicked.connect(self.refresh)
        layout.addWidget(refresh)
        if context_callback is not None:
            assistant=QPushButton("Ask local AI about recorded aggregates")
            assistant.clicked.connect(self.open_context)
            layout.addWidget(assistant)
        row=QHBoxLayout()
        self.symbol=QLineEdit()
        self.symbol.setPlaceholderText("Symbol")
        self.kind=QComboBox()
        self.kind.addItems(["Stock","ETF","Fund","Crypto"])
        self.currency=QComboBox()
        self.currency.addItems(["GBP","USD","EUR"])
        self.qty=QLineEdit()
        self.qty.setPlaceholderText("Quantity")
        self.cost=QLineEdit()
        self.cost.setPlaceholderText("Cost / unit")
        self.price=QLineEdit()
        self.price.setPlaceholderText("Price / unit (optional)")
        for widget in (self.symbol,self.kind,self.currency,self.qty,self.cost,self.price):
            row.addWidget(widget)
        layout.addLayout(row)
        add=QPushButton("Add manual holding")
        add.clicked.connect(self.add)
        layout.addWidget(add)
        self.table=QTableWidget(0,7)
        self.table.setHorizontalHeaderLabels(["Symbol","Type","Currency","Quantity","Value","P&L","Price source / time"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table,1)
        update=QHBoxLayout()
        self.new_price=QLineEdit()
        self.new_price.setPlaceholderText("New manual price")
        update.addWidget(self.new_price)
        button=QPushButton("Update selected price")
        button.clicked.connect(self.update_price)
        update.addWidget(button)
        quote=QPushButton("Provider price")
        quote.clicked.connect(self.public_quote)
        update.addWidget(quote)
        remove=QPushButton("Remove selected")
        remove.clicked.connect(self.remove)
        update.addWidget(remove)
        layout.addLayout(update)
        self.summary=QLabel("No portfolio loaded")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        layout.addWidget(QLabel("Mathematical projection (not a forecast)"))
        scenario=QHBoxLayout()
        self.start=QLineEdit("0")
        self.start.setPlaceholderText("Starting value")
        self.monthly=QLineEdit("0")
        self.monthly.setPlaceholderText("Monthly contribution")
        self.rate=QLineEdit("0")
        self.rate.setPlaceholderText("Annual return %")
        self.years=QSpinBox()
        self.years.setRange(0,65)
        self.years.setValue(10)
        self.years.setSuffix(" years")
        for title,widget in [("Start",self.start),("Monthly",self.monthly),("Assumed annual %",self.rate),("Years",self.years)]:
            scenario.addWidget(QLabel(title))
            scenario.addWidget(widget)
        layout.addLayout(scenario)
        calc=QPushButton("Calculate scenario")
        calc.clicked.connect(self.calculate)
        layout.addWidget(calc)
        self.result=QLabel("Assumptions only; fees, tax and inflation excluded.")
        self.result.setWordWrap(True)
        layout.addWidget(self.result)

    def open_context(self):
        from .financial_context_ui import FinancialContextDialog
        dialog=FinancialContextDialog(self.runtime,self.service,"investment",self.context_callback,self)
        dialog.exec()
        dialog.deleteLater()

    def service(self):
        if self.portfolio is None:
            self.portfolio=Portfolio(self.runtime.config.root/"investments.db",Credentials())
        return self.portfolio
    def refresh(self):
        try:
            rows=self.service().holdings()
            self.ids=[h["id"] for h in rows]
            self.table.setRowCount(len(rows))
            for index,h in enumerate(rows):
                price_label="Missing"
                if h.get("price_date"):
                    price_label=f"{h['source']} · trading day {h['price_date']} · recorded, not live"
                    age=(datetime.now(timezone.utc).date()-date.fromisoformat(h["price_date"])).days
                    if not 0<=age<=7:price_label+=" · stale / clock mismatch"
                elif h["price_at"] is not None:
                    price_label=f"{h['source']} · {h['price_at'][:19]} UTC"
                    if h["source"]=="Coinbase Exchange":
                        age=(datetime.now(timezone.utc)-datetime.fromisoformat(h["price_at"])).total_seconds()
                        price_label+= " · stale / clock mismatch" if age>300 or age< -30 else " · recent snapshot"
                values=[h["symbol"],h["kind"],h["currency"],h["quantity"],
                        "Unavailable" if h["value"] is None else f"{h['value']:,.2f}",
                        "Unavailable" if h["pnl"] is None else f"{h['pnl']:,.2f}",
                        price_label]
                for col,value in enumerate(values):
                    self.table.setItem(index,col,QTableWidgetItem(str(value)))
            self.summary.setText(" | ".join(f"{c} priced value {v['known_value']:,.2f}; P&L {v['known_pnl']:,.2f}; {v['unpriced']} unpriced" for c,v in self.service().totals().items()) or "No holdings")
            self.status.setText("Recorded portfolio · manual or explicitly saved public snapshots; not continuously updated")
        except Exception:
            self.status.setText("Encrypted portfolio unavailable.")
    def add(self):
        try:
            self.service().add(self.symbol.text(),self.kind.currentText(),self.currency.currentText(),self.qty.text(),self.cost.text(),self.price.text())
            self.symbol.clear()
            self.refresh()
        except Exception:
            self.status.setText("Check symbol, quantity, unit cost and optional price.")
    def selected(self):
        row=self.table.currentRow()
        return self.ids[row] if 0<=row<len(self.ids) else None
    def update_price(self):
        ident=self.selected()
        if ident:
            try:
                self.service().update_price(ident,self.new_price.text())
                self.refresh()
            except Exception:
                self.status.setText("Invalid manual price.")
    def public_quote(self):
        ident=self.selected()
        if not ident:
            self.status.setText("Select a holding first.")
            return
        if not self.runtime.config.external_allowed():
            self.status.setText("External requests are disabled in Settings.")
            return
        try:
            portfolio=self.service()
            holding=next(h for h in portfolio.holdings() if h["id"]==ident)
            if holding["kind"]=="Crypto":
                dialog=MarketQuoteDialog(self.runtime,portfolio,holding,self)
            elif holding["kind"] in ("Stock","ETF") and holding["currency"]=="USD":
                from .equity_quote_ui import EquityQuoteDialog
                dialog=EquityQuoteDialog(self.runtime,portfolio,holding,self)
            else:
                self.status.setText("Provider prices support cryptocurrencies and USD US stocks/ETFs. Other holdings require a manual price.")
                return
            dialog.exec()
            dialog.timer.stop()
            dialog.deleteLater()
            self.refresh()
        except Exception:
            self.status.setText("Public price dialog unavailable.")

    def remove(self):
        ident=self.selected()
        if ident and QMessageBox.question(self,"Remove holding","Remove this manual holding?") == QMessageBox.StandardButton.Yes:
            self.service().remove(ident)
            self.refresh()
    def calculate(self):
        from decimal import Decimal
        try:
            value=projection(self.start.text(),self.monthly.text(),Decimal(self.rate.text())/100,self.years.value())
            self.result.setText(f"Scenario outcome: {value:,.2f} in the same currency. Assumptions only; not a prediction.")
        except Exception:
            self.result.setText("Invalid scenario assumptions.")
