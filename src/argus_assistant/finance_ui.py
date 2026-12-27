from datetime import date
from PySide6.QtCore import QDate, QTimer
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox,
    QPushButton, QDateEdit, QTableWidget, QTableWidgetItem, QFileDialog, QAbstractItemView, QCheckBox)
from .finance import Ledger
from .finance_overview_ui import FinanceOverview
from .security import Credentials

class FinancePage(QWidget):
    def __init__(self, runtime, ledger=None, context_callback=None):
        super().__init__()
        self.runtime = runtime
        self.context_callback=context_callback
        self.ledger = ledger
        self.future = None
        self.currency_by_id = {}
        layout = QVBoxLayout(self)
        self.status = QLabel("Manual finance workspace. No bank accounts are connected.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        refresh = QPushButton("Load encrypted accounts")
        refresh.clicked.connect(self.refresh)
        layout.addWidget(refresh)
        if runtime is not None:
            banking=QPushButton("Authorised bank data preview")
            banking.clicked.connect(self.open_banking)
            layout.addWidget(banking)
            exchange=QPushButton("ECB reference rates / currency conversion")
            exchange.clicked.connect(self.open_exchange)
            layout.addWidget(exchange)
        self.overview=FinanceOverview()
        layout.addWidget(self.overview)
        if context_callback is not None:
            assistant=QPushButton("Ask local AI about recorded aggregates")
            assistant.clicked.connect(self.open_context)
            layout.addWidget(assistant)
        account_form = QHBoxLayout()
        self.account_name = QLineEdit()
        self.account_name.setPlaceholderText("Account name")
        self.currency = QComboBox()
        self.currency.addItems(["GBP","USD","EUR"])
        self.opening = QLineEdit("0.00")
        self.opening.setPlaceholderText("Opening balance")
        for w in (self.account_name,self.currency,self.opening):
            account_form.addWidget(w)
        add = QPushButton("Add account")
        add.clicked.connect(self.add_account)
        account_form.addWidget(add)
        layout.addLayout(account_form)
        self.accounts = QComboBox()
        self.accounts.setPlaceholderText("No recorded account loaded")
        self.accounts.currentIndexChanged.connect(self.show_transactions)
        layout.addWidget(self.accounts)
        self.summary = QLabel("No account selected")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        tx = QHBoxLayout()
        self.day = QDateEdit(QDate.currentDate())
        self.day.setCalendarPopup(True)
        self.day.setDisplayFormat("yyyy-MM-dd")
        self.description = QLineEdit()
        self.description.setPlaceholderText("Description")
        self.amount = QLineEdit()
        self.amount.setPlaceholderText("Signed amount")
        self.category = QLineEdit()
        self.category.setPlaceholderText("Category")
        for w in (self.day,self.description,self.amount,self.category):
            tx.addWidget(w)
        layout.addLayout(tx)
        controls = QHBoxLayout()
        add_tx = QPushButton("Add transaction")
        add_tx.clicked.connect(self.add_tx)
        controls.addWidget(add_tx)
        self.import_button = QPushButton("Import CSV")
        self.import_button.clicked.connect(self.import_csv)
        controls.addWidget(self.import_button)
        ofx=QPushButton("Import OFX 2")
        ofx.clicked.connect(self.import_ofx)
        controls.addWidget(ofx)
        reconcile=QPushButton("Compare statement balance")
        reconcile.clicked.connect(self.open_reconciliation)
        controls.addWidget(reconcile)
        layout.addLayout(controls)
        self.auto_category = QCheckBox("Fill blank categories from matching account history")
        self.auto_category.setToolTip("Opt-in for new transactions and CSV imports. Only unambiguous earlier manually labelled matches are used.")
        layout.addWidget(self.auto_category)
        self.table = QTableWidget(0,4)
        self.table.setHorizontalHeaderLabels(["Date","Description","Category","Amount"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 1)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(200)

    def open_reconciliation(self):
        ident=self.accounts.currentData()
        if not ident or self.future is not None:return
        from .reconciliation_ui import ReconciliationDialog
        dialog=ReconciliationDialog(self.service(),ident,self.currency_by_id[ident],self)
        dialog.exec()
        dialog.deleteLater()

    def open_exchange(self):
        from .exchange_rates_ui import ExchangeRatesDialog
        dialog=ExchangeRatesDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def open_banking(self):
        from .banking_read_ui import BankingPreviewDialog
        dialog=BankingPreviewDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def open_context(self):
        from .financial_context_ui import FinancialContextDialog
        dialog=FinancialContextDialog(self.runtime,self.service,"finance",self.context_callback,self)
        dialog.exec()
        dialog.deleteLater()

    def service(self):
        if self.ledger is None:
            self.ledger = Ledger(self.runtime.config.root / "finance.db", Credentials())
        return self.ledger

    def refresh(self):
        try:
            selected = self.accounts.currentData()
            rows = self.service().balances()
            self.accounts.blockSignals(True)
            self.accounts.clear()
            self.currency_by_id = {row["id"]:row["currency"] for row in rows}
            for row in rows:
                self.accounts.addItem(f"{row['name']} · {row['currency']} {row['balance']:,.2f}", row["id"])
            index = self.accounts.findData(selected)
            if index >= 0:
                self.accounts.setCurrentIndex(index)
            elif rows:self.accounts.setCurrentIndex(0)
            self.accounts.blockSignals(False)
            summary = self.service().month(date.today().strftime("%Y-%m"))
            self.overview.set_totals(rows,summary)
            self.summary.setText("This month: " + (" | ".join(f"{c}: income {t['income']:,.2f}, spending {t['spending']:,.2f}" for c,t in summary.items()) or "no recorded transactions"))
            self.show_transactions()
            self.status.setText("Manual accounts · balances calculated from entered data")
        except Exception:
            self.accounts.blockSignals(False)
            self.overview.clear()
            self.status.setText("Encrypted finance data is unavailable.")

    def show_transactions(self, *_):
        ident = self.accounts.currentData()
        self.table.setRowCount(0)
        if not ident:
            return
        try:
            rows = self.service().transactions(ident)
            self.table.setRowCount(len(rows))
            for i,row in enumerate(rows):
                for col,value in enumerate((row["date"],row["name"],row["category"] + (" (suggested)" if row.get("auto_category") else ""),row["amount"])):
                    self.table.setItem(i,col,QTableWidgetItem(str(value)))
        except Exception:
            self.status.setText("Could not load transactions.")

    def add_account(self):
        try:
            self.service().add_account(self.account_name.text(),self.currency.currentText(),self.opening.text())
            self.account_name.clear()
            self.refresh()
        except Exception:
            self.status.setText("Account could not be saved. Check name, amount and secure storage.")

    def add_tx(self):
        if not self.accounts.currentData():
            self.status.setText("Select an account first.")
            return
        try:
            self.service().add_transaction(self.accounts.currentData(),self.day.date().toString("yyyy-MM-dd"),
                                           self.description.text(),self.amount.text(),self.category.text(),
                                           auto_category=self.auto_category.isChecked())
            self.description.clear()
            self.amount.clear()
            self.category.clear()
            self.refresh()
        except Exception:
            self.status.setText("Transaction could not be saved. Check the date and signed amount.")

    def import_ofx(self):
        ident=self.accounts.currentData()
        if not ident or self.future is not None:return
        from .ofx_import_ui import OfxImportDialog
        dialog=OfxImportDialog(self.runtime,self.service(),ident,self.currency_by_id[ident],self.auto_category.isChecked(),self)
        dialog.exec()
        dialog.deleteLater()
        self.refresh()

    def import_csv(self):
        ident = self.accounts.currentData()
        if not ident or self.future is not None:
            return
        path,_ = QFileDialog.getOpenFileName(self,"Import statement CSV","","CSV (*.csv)")
        if not path:
            return
        self.import_button.setEnabled(False)
        self.status.setText("Importing statement. Required columns: date, description, amount.")
        self.future = self.runtime.tasks.submit(self.service().import_csv,ident,path,auto_category=self.auto_category.isChecked())

    def poll(self):
        if self.future is not None and self.future.done():
            try:
                added,skipped = self.future.result()
                self.refresh()
                self.status.setText(f"Imported {added} transactions · {skipped} possible duplicates skipped. Review balances.")
            except Exception:
                self.refresh()
                self.status.setText("Import failed. Invalid or duplicate data was not partially committed; review your CSV.")
            self.future = None
            self.import_button.setEnabled(True)
