from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QPlainTextEdit
from .finance_insights import unusual_spending


class FinanceInsightsPage(QWidget):
    def __init__(self, service):
        super().__init__()
        self.service = service
        layout = QVBoxLayout(self)
        self.status = QLabel("Review unusual recorded spending in the last 30 days. Flags compare each payment with at least three earlier dates for the same merchant and account. This is not fraud detection or a bank alert.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.button = QPushButton("Review recent recorded payments")
        self.button.clicked.connect(self.refresh)
        layout.addWidget(self.button)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output, 1)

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
