"""Read-only ledger overview. All values are entered/imported, not live bank values."""
from decimal import Decimal
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QFrame,QGridLayout,QVBoxLayout,QLabel,QComboBox
from datetime import date


def totals_by_currency(balances,month):
    result={}
    for row in balances:
        currency=row["currency"]
        totals=result.setdefault(currency,[Decimal(0),Decimal(0),Decimal(0)])
        totals[0]+=row["balance"]
    for currency,totals in month.items():
        if currency in result:
            result[currency][1]=totals["income"]
            result[currency][2]=totals["spending"]
    return result


class FinanceOverview(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.totals={}
        layout=QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        self.currency=QComboBox()
        self.currency.setAccessibleName("Overview currency")
        self.currency.setPlaceholderText("Load accounts to choose a currency")
        self.currency.setEnabled(False)
        self.currency.currentTextChanged.connect(self.render)
        layout.addWidget(self.currency)
        row=QGridLayout()
        row.setSpacing(8)
        self.values=[]
        for i,title in enumerate(("Recorded balance","Month income","Month outflows","Month net flow")):
            card=QFrame()
            card.setObjectName("panel")
            inner=QVBoxLayout(card)
            inner.setContentsMargins(10,10,10,10)
            name=QLabel(title)
            name.setObjectName("muted")
            name.setWordWrap(True)
            value=QLabel("—")
            value.setTextFormat(Qt.TextFormat.PlainText)
            value.setWordWrap(True)
            value.setObjectName("dashboardValue")
            inner.addWidget(name)
            inner.addWidget(value)
            self.values.append(value)
            row.addWidget(card,0,i)
            row.setColumnStretch(i,1)
        layout.addLayout(row)
        self.note=QLabel("Load recorded accounts to see the overview. No live bank connection.")
        self.note.setWordWrap(True)
        self.note.setObjectName("muted")
        layout.addWidget(self.note)

    def set_totals(self,balances,month):
        current=self.currency.currentText()
        self.totals=totals_by_currency(balances,month)
        self.currency.blockSignals(True)
        self.currency.clear()
        self.currency.addItems(sorted(self.totals))
        self.currency.setEnabled(bool(self.totals))
        if self.totals:self.currency.setCurrentIndex(0)
        if current in self.totals:self.currency.setCurrentText(current)
        self.currency.blockSignals(False)
        self.render()

    def render(self,*_):
        currency=self.currency.currentText()
        if currency not in self.totals:
            for value in self.values:value.setText("—")
            self.note.setText("No recorded accounts loaded. No live bank connection.")
            return
        balance,income,spending=self.totals[currency]
        for value,amount in zip(self.values,(balance,income,spending,income-spending)):
            value.setText(f"{currency} {amount:,.2f}")
        self.note.setText(f"{date.today():%B %Y} · recorded entries (including dated future entries in the ledger). Transfers may distort flows. Currencies are never combined.")

    def clear(self):
        self.set_totals([], {})
