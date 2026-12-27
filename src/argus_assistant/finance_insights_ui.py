from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QPlainTextEdit, QCheckBox, QMessageBox
from .finance_insights import unusual_spending, SpendingAlertTracker


class FinanceInsightsPage(QWidget):
    def __init__(self, service, runtime=None, notify=None, unlocked=lambda:True):
        super().__init__()
        self.service = service
        self.runtime,self.notify,self.unlocked=runtime,notify,unlocked
        self.alert_future=None
        self.alert_tracker=SpendingAlertTracker()
        layout = QVBoxLayout(self)
        self.status = QLabel("Review unusual recorded spending in the last 30 days. Flags compare each payment with at least three earlier dates for the same merchant and account. This is not fraud detection or a bank alert.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.button = QPushButton("Review recent recorded payments")
        self.button.clicked.connect(self.refresh)
        layout.addWidget(self.button)
        if runtime is not None and notify is not None:
            self.alerts=QCheckBox("Review recorded payments every 5 minutes this session")
            self.alerts.toggled.connect(self.toggle_alerts)
            layout.addWidget(self.alerts)
            self.alert_timer=QTimer(self)
            self.alert_timer.setInterval(300000)
            self.alert_timer.timeout.connect(self.check_alerts)
            self.alert_poll=QTimer(self)
            self.alert_poll.setInterval(200)
            self.alert_poll.timeout.connect(self.poll_alerts)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output, 1)

    def toggle_alerts(self,enabled):
        if not enabled:
            self.alert_timer.stop()
            if self.alert_future is not None:self.alert_future.cancel()
            return
        if QMessageBox.question(self,"Approve session spending reviews",
                                "Read recorded encrypted transactions now and every five minutes while ARGUS is unlocked? Only a generic count of newly flagged items will appear in session notifications. No bank connection or fraud detection.",
                                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:
            self.alerts.blockSignals(True)
            self.alerts.setChecked(False)
            self.alerts.blockSignals(False)
            return
        self.alert_timer.start()
        self.check_alerts()

    def check_alerts(self):
        if self.alert_future is not None or not self.alerts.isChecked() or not self.unlocked():return
        def work():
            ledger=self.service()
            return unusual_spending(ledger.transactions(),ledger.accounts())
        self.alert_future=self.runtime.tasks.submit(work)
        self.alert_poll.start()

    def poll_alerts(self):
        if self.alert_future is None or not self.alert_future.done():return
        future,self.alert_future=self.alert_future,None
        self.alert_poll.stop()
        if not self.alerts.isChecked() or not self.unlocked():return
        try:
            count=self.alert_tracker.check(future.result())
            if count:self.notify(f"{count} new recorded-payment review item(s). Open Finance → Spending review. Not a bank alert.")
        except Exception:
            self.status.setText("Scheduled recorded-payment review unavailable. No alert inferred.")

    def pause_alerts(self):
        if hasattr(self,"alerts"):
            self.alerts.setChecked(False)

    def refresh(self):
        try:
            ledger = self.service()
            rows = unusual_spending(ledger.transactions(), ledger.accounts())
            lines = [f"{r['date']} · {r['description']} · {r['account']}\n"
                     f"{r['currency']} {r['amount']:,.2f} vs earlier median {r['typical']:,.2f} "
                     f"({r['days']} earlier dates)" for r in rows[:100]]
            if len(rows) > 100:
                lines.append(f"{len(rows)-100} additional flagged payments not shown.")
            self.output.setPlainText("\n\n".join(lines) or "No unusually large payments identified by this rule. Missing or incomplete records may hide changes.")
        except Exception:
            self.output.setPlainText("Encrypted transaction records unavailable.")


class CashFlowPage(QWidget):
    def __init__(self, service):
        super().__init__()
        self.service = service
        layout = QVBoxLayout(self)
        status = QLabel("30-day cash flow scenario using the daily average of the previous three complete calendar months of recorded income and spending. Requires entries in all three months; this does not establish that statements are complete. Future-dated entries are excluded. Transfers may distort income/spending totals. No live bank balances or scheduled payments.")
        status.setWordWrap(True)
        layout.addWidget(status)
        button = QPushButton("Calculate recorded cash flow scenario")
        button.clicked.connect(self.refresh)
        layout.addWidget(button)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)

    def refresh(self):
        from .finance_insights import cash_flow_projection
        try:
            ledger = self.service()
            rows = cash_flow_projection(ledger.transactions(), ledger.accounts())
            lines = []
            for row in rows:
                c = row["currency"]
                line = (f"{row['account']} · {c}\nRecorded balance: {row['balance']:,.2f}\n"
                        f"Months with entries: {row['months']}/3 · future-dated entries excluded: {row['future_entries']}")
                if row["projected"] is None:
                    line += "\nInsufficient recorded history for projection."
                else:
                    line += (f"\nEstimated income: {row['income']:,.2f} · estimated outflows: {row['spending']:,.2f}"
                             f"\nProjected balance: {row['projected']:,.2f}")
                lines.append(line)
            self.output.setPlainText("\n\n".join(lines) or "No recorded accounts.")
        except Exception:
            self.output.setPlainText("Encrypted finance data is unavailable.")
