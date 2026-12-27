"""Manually authorised transient bank balance preview; no ledger mutation."""
import time
from PySide6.QtCore import QDate,QTimer,Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QLabel,QLineEdit,QComboBox,
                               QCheckBox,QPushButton,QPlainTextEdit,QMessageBox,QDateEdit,QHBoxLayout)
from .banking_read import BankBalanceClient,BankUnavailable,BankTransactionRequestClient

class BankingPreviewDialog(QDialog):
    def __init__(self,runtime,parent=None,client=None):
        super().__init__(parent)
        self.runtime=runtime
        self.client=client or BankBalanceClient()
        self.transaction_client=BankTransactionRequestClient()
        self.future=self.last_request=None
        self.mode=None
        self.setWindowTitle("ARGUS · Authorised bank data preview")
        self.resize(630,620)
        layout=QVBoxLayout(self)
        self.status=QLabel("Optional TrueLayer Data v3 read-only account, balance and transaction-request status preview. Requires your own already authorised Data connection and short-lived data-scoped client token. Discover accounts or enter an account ID manually. No bank login, payments, automatic sync or storage. Transaction amounts are not yet displayed. Sandbox is selected by default.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.environment=QComboBox()
        self.environment.addItem("Sandbox (test data)","sandbox")
        self.environment.addItem("Production (authorised real data)","production")
        layout.addWidget(self.environment)
        self.fields=[]
        for hint in ("Short-lived Data v3 bearer token","Authorised Connection-Id","Connected account ID"):
            field=QLineEdit()
            field.setEchoMode(QLineEdit.EchoMode.Password)
            field.setPlaceholderText(hint)
            field.setAccessibleName(hint)
            field.setMaxLength(8192 if not self.fields else 200)
            self.fields.append(field)
            layout.addWidget(field)
        self.accounts=QComboBox()
        self.accounts.setAccessibleName("Discovered account selection")
        self.accounts.addItem("No accounts discovered",None)
        self.accounts.currentIndexChanged.connect(self.select_account)
        layout.addWidget(self.accounts)
        self.environment.currentIndexChanged.connect(self.clear_accounts)
        self.consent=QCheckBox("I am authorised to access this connection, account and token")
        layout.addWidget(self.consent)
        self.discover=QPushButton("Approve connected account discovery")
        self.discover.clicked.connect(lambda:self.collect(mode="accounts"))
        layout.addWidget(self.discover)
        self.fetch=QPushButton("Approve one balance request")
        self.fetch.clicked.connect(self.collect)
        layout.addWidget(self.fetch)
        dates=QHBoxLayout()
        today=QDate.currentDate()
        self.start_date=QDateEdit(today.addDays(-30))
        self.end_date=QDateEdit(today)
        for label,editor in (("From",self.start_date),("To",self.end_date)):
            dates.addWidget(QLabel(label))
            editor.setCalendarPopup(True)
            editor.setDisplayFormat("yyyy-MM-dd")
            editor.setMaximumDate(today)
            editor.setAccessibleName(f"Transaction request {label.lower()} date")
            dates.addWidget(editor)
        layout.addLayout(dates)
        self.request_id=QLineEdit()
        self.request_id.setEchoMode(QLineEdit.EchoMode.Password)
        self.request_id.setMaxLength(36)
        self.request_id.setPlaceholderText("Transaction request UUID (status check only)")
        self.request_id.setAccessibleName("Transaction request ID")
        layout.addWidget(self.request_id)
        self.create_request=QPushButton("Approve one transaction data request")
        self.create_request.clicked.connect(lambda:self.collect(mode="transaction_create"))
        layout.addWidget(self.create_request)
        self.check_request=QPushButton("Approve one transaction status check")
        self.check_request.clicked.connect(lambda:self.collect(mode="transaction_status"))
        layout.addWidget(self.check_request)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def clear_accounts(self,*_):
        self.accounts.clear()
        self.accounts.addItem("No accounts discovered",None)
        for field in self.fields:field.clear()
        self.output.clear()
        self.request_id.clear()
        self.consent.setChecked(False)

    def select_account(self,*_):
        ident=self.accounts.currentData()
        if ident:self.fields[2].setText(ident)

    def collect(self,checked=False,*,mode="balance"):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        if not self.consent.isChecked() or not all(f.text().strip() for f in (self.fields[:2] if mode=="accounts" else self.fields)):
            self.status.setText("Enter authorised connection details and confirm access.")
            return
        if self.last_request is not None and time.monotonic()-self.last_request<60:
            self.status.setText("Allow 60 seconds between requests. Provider limits may be stricter.")
            return
        if mode=="transaction_status" and not self.request_id.text().strip():
            self.status.setText("Enter the transaction request UUID.")
            return
        environment=self.environment.currentData()
        endpoint={"accounts":"connected account list","balance":"balance",
                  "transaction_create":"transaction data request (creates a read-only retrieval job)",
                  "transaction_status":"transaction request status"}[mode]
        if QMessageBox.question(self,"Approve bank data request",f"Send these credentials only to the official TrueLayer {environment} Data v3 {endpoint} endpoint? This is one read-only request. Nothing is stored or imported.",
              QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        if not self.runtime.config.external_allowed():return
        token,connection,account=(f.text().strip() for f in self.fields)
        self.last_request=time.monotonic()
        self.output.clear()
        self.fetch.setEnabled(False)
        self.discover.setEnabled(False)
        self.create_request.setEnabled(False)
        self.check_request.setEnabled(False)
        self.request_id.setEnabled(False)
        self.start_date.setEnabled(False)
        self.end_date.setEnabled(False)
        self.accounts.setEnabled(False)
        self.environment.setEnabled(False)
        self.consent.setChecked(False)
        for f in self.fields:f.clear()
        self.mode=mode
        self.status.setText(f"Requesting {endpoint}…")
        if mode=="accounts":
            self.accounts.clear()
            self.accounts.addItem("No accounts discovered",None)
            self.future=self.runtime.tasks.submit(self.client.accounts,environment,token,connection,approved=True)
        elif mode=="transaction_create":
            self.request_id.clear()
            self.future=self.runtime.tasks.submit(self.transaction_client.create,environment,token,connection,account,
                  self.start_date.date().toString("yyyy-MM-dd"),self.end_date.date().toString("yyyy-MM-dd"),approved=True)
        elif mode=="transaction_status":
            self.future=self.runtime.tasks.submit(self.transaction_client.status,environment,token,connection,account,
                  self.request_id.text().strip(),approved=True)
        else:
            self.future=self.runtime.tasks.submit(self.client.fetch,environment,token,connection,account,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        future,self.future=self.future,None
        self.timer.stop()
        self.fetch.setEnabled(True)
        self.discover.setEnabled(True)
        self.create_request.setEnabled(True)
        self.check_request.setEnabled(True)
        self.request_id.setEnabled(True)
        self.start_date.setEnabled(True)
        self.end_date.setEnabled(True)
        self.accounts.setEnabled(True)
        self.environment.setEnabled(True)
        try:
            row=future.result()
            if self.mode in ("transaction_create","transaction_status"):
                self.request_id.setText(row.ident)
                lines=[f"Environment: {row.environment}",f"Request status: {row.status}",f"Retrieved (UTC): {row.retrieved_at}",
                       "Only request status is displayed. Transaction records are discarded: monetary item schema is not yet verified.",
                       "No auto-polling. For a pending request, enter authorised credentials again and approve a status check after the cooldown."]
                self.output.setPlainText("\n".join(lines))
                self.status.setText("Read-only retrieval status ready. No bank records saved or imported.")
                return
            if self.mode=="accounts":
                self.accounts.clear()
                self.accounts.addItem("Select a discovered account",None)
                for index,account in enumerate(row.accounts,1):
                    self.accounts.addItem(f"{index} · {account.currency} {account.account_type} · {account.customer_segment}",account.ident)
                self.output.setPlainText(f"Environment: {row.environment}\nAccounts returned: {len(row.accounts)}\nRetrieved (UTC): {row.retrieved_at}\n"
                    + ("Provider page may be incomplete; pagination not yet supported.\n" if row.potentially_incomplete else "")
                    + "Account holder names, bank account numbers and sort codes are not shown or retained. Select an account, re-enter the authorised token and connection, then approve a separate balance request.")
                self.status.setText("Account discovery ready. No data saved.")
                return
            lines=[f"Environment: {row.environment}","Provider-reported current balance: "+f"{row.currency} {row.current:,.2f}",
                   "Available balance (can include overdraft): "+(f"{row.currency} {row.available:,.2f}" if row.available is not None else "Not reported"),
                   "Overdraft facility: "+(f"{row.currency} {row.overdraft:,.2f}" if row.overdraft is not None else "Not reported"),
                   f"Retrieved (UTC): {row.retrieved_at}","Provider observation timestamp not supplied. Not a live or reconciled ledger balance."]
            self.output.setPlainText("\n".join(lines))
            self.status.setText("Read-only preview ready. No data was saved or imported.")
        except BankUnavailable as exc:
            self.status.setText(str(exc))
        except Exception:
            self.status.setText("Bank data unavailable. Check authorised credentials and provider access.")

    def done(self,result):
        self.timer.stop()
        if self.future is not None:self.future.cancel()
        self.future=None
        self.accounts.clear()
        self.output.clear()
        self.request_id.clear()
        for field in self.fields:field.clear()
        super().done(result)
