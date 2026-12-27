from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QPushButton,QListWidget,QListWidgetItem,QPlainTextEdit,QMessageBox,QComboBox
from .portfolio_history import capture_valuation,valuation_history,delete_valuation,series_for_currency
from .portfolio_history_chart import ValuationChart


class PortfolioHistoryDialog(QDialog):
    def __init__(self,portfolio,parent=None):
        super().__init__(parent)
        self.portfolio=portfolio
        self.records={}
        self.history=[]
        self.setWindowTitle("Recorded portfolio valuation history")
        self.resize(620,480)
        layout=QVBoxLayout(self)
        self.status=QLabel("Capture recorded portfolio values on demand. Prices may be stale. Each currency is separate; unpriced holdings excluded. Changes in holdings or deposits affect values, so this is not an investment-return series.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.save=QPushButton("Capture current recorded valuation")
        self.save.clicked.connect(self.capture)
        layout.addWidget(self.save)
        self.rows=QListWidget()
        self.rows.setAccessibleName("Encrypted portfolio valuations")
        self.rows.currentItemChanged.connect(self.select)
        layout.addWidget(self.rows,1)
        self.detail=QPlainTextEdit()
        self.detail.setReadOnly(True)
        layout.addWidget(self.detail,1)
        self.currency=QComboBox()
        self.currency.setAccessibleName("Valuation chart currency")
        self.currency.currentTextChanged.connect(self.update_chart)
        layout.addWidget(self.currency)
        self.chart=ValuationChart()
        layout.addWidget(self.chart)
        self.remove=QPushButton("Delete selected valuation snapshot")
        self.remove.clicked.connect(self.delete)
        self.remove.setEnabled(False)
        layout.addWidget(self.remove)
        self.reload()

    def reload(self):
        self.records.clear()
        self.history=[]
        self.currency.clear()
        self.chart.set_points("",[])
        self.rows.clear()
        self.detail.clear()
        self.remove.setEnabled(False)
        try:
            history=valuation_history(self.portfolio)
            self.history=history[:100]
            self.currency.addItems(sorted({row["currency"] for rec in self.history for row in rec["rows"]}))
            for record in self.history:
                self.records[record["id"]]=record
                item=QListWidgetItem(record["captured_at"])
                item.setData(Qt.ItemDataRole.UserRole,record["id"])
                self.rows.addItem(item)
            if len(history)>100:
                self.status.setText(f"Showing 100 of {len(history)} snapshots. Older records remain encrypted.")
        except Exception:
            self.status.setText("Encrypted valuation history unavailable.")

    def update_chart(self,currency):
        if not hasattr(self,"chart"):return
        try:self.chart.set_points(currency,series_for_currency(self.history,currency))
        except Exception:self.chart.set_points(currency,[])

    def capture(self):
        if QMessageBox.question(self,"Save recorded portfolio snapshot","Save current recorded holdings totals and priced cost basis in encrypted history? No live price refresh or transaction.",
                                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        try:
            capture_valuation(self.portfolio,True)
            self.reload()
        except Exception:
            self.status.setText("Snapshot could not be saved. Check recorded holdings and secure storage.")

    def select(self,item,previous=None):
        record=self.records.get(item.data(Qt.ItemDataRole.UserRole)) if item else None
        self.remove.setEnabled(record is not None)
        self.detail.clear()
        if record is not None:
            self.detail.setPlainText("\n\n".join(
                f"{r['currency']} {r['known_value']} recorded priced value\n"
                f"Priced cost basis: {r['priced_cost_basis']} · Unrealised P&L: {r['unrealised_pnl']}\n"
                f"{r['priced']} priced holdings · {r['unpriced']} unpriced excluded"
                for r in record["rows"]))

    def delete(self):
        item=self.rows.currentItem()
        if item is None:return
        if QMessageBox.question(self,"Delete valuation snapshot","Delete this recorded snapshot only? Holdings are unchanged.",
                                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        try:
            delete_valuation(self.portfolio,item.data(Qt.ItemDataRole.UserRole),True)
            self.reload()
        except Exception:
            self.status.setText("Snapshot could not be deleted.")
