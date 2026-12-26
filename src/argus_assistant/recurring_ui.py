from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QPlainTextEdit
from .recurring import potential_recurring

class RecurringPage(QWidget):
    def __init__(self,service):
        super().__init__()
        self.service=service
        layout=QVBoxLayout(self)
        self.status=QLabel("Possible recurring monthly outflows from at least three similar recorded transactions. These are estimates, not confirmed subscriptions, direct debits or scheduled payments.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        button=QPushButton("Analyse recorded transactions")
        button.clicked.connect(self.refresh)
        layout.addWidget(button)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)

    def refresh(self):
        try:
            ledger=self.service()
            matches=potential_recurring(ledger.transactions(),ledger.accounts())
            self.output.setPlainText("\n\n".join(
                f"{r['description']} · {r['currency']} {r['amount']:,.2f}\nLast recorded: {r['last']} · next estimate: {r['next_estimate']}\nEvidence: {r['evidence']} similar monthly outflows"
                for r in matches) or "No recurring patterns found in the available manual records.")
        except Exception:
            self.status.setText("Encrypted transaction records unavailable.")
