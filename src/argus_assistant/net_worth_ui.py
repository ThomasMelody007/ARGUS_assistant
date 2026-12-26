from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QPlainTextEdit,QMessageBox
from .net_worth import recorded_net_worth, save_snapshot, snapshots


class NetWorthPage(QWidget):
    def __init__(self, ledger_service, portfolio_service):
        super().__init__()
        self.ledger_service=ledger_service
        self.portfolio_service=portfolio_service
        layout=QVBoxLayout(self)
        note=QLabel("Recorded net worth only: positive account balances plus manually priced holdings minus negative account balances. No exchange-rate conversion; excludes unrecorded assets and debts. Avoid recording the same investment in both accounts and holdings. Manual prices may be stale.")
        note.setWordWrap(True)
        layout.addWidget(note)
        refresh=QPushButton("Calculate recorded net worth")
        refresh.clicked.connect(self.refresh)
        layout.addWidget(refresh)
        save=QPushButton("Save encrypted valuation snapshot")
        save.clicked.connect(self.save)
        layout.addWidget(save)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.history=QPlainTextEdit()
        self.history.setReadOnly(True)
        layout.addWidget(self.history,1)

    def refresh(self):
        try:
            ledger=self.ledger_service()
            rows=recorded_net_worth(ledger,self.portfolio_service())
            self.output.setPlainText("\n\n".join(
                f"{r['currency']} · recorded known net: {r['known_net']:,.2f}\n"
                f"Positive accounts {r['cash']:,.2f} · negative accounts {r['debt']:,.2f} · priced holdings {r['holdings']:,.2f}\n"
                f"Unpriced holdings excluded: {r['unpriced']} · future-dated entries excluded: {r['future']}"
                for r in rows) or "No recorded accounts or holdings.")
            history=snapshots(ledger)
            lines=[f"{item['at']} · "+ " | ".join(f"{r['currency']} {r['known_net']} ({r['unpriced']} unpriced)" for r in item["rows"]) for item in history[:30]]
            if len(history)>30:
                lines.append(f"{len(history)-30} older snapshots not shown.")
            self.history.setPlainText("\n".join(lines) or "No saved valuation snapshots.")
        except Exception:
            self.output.setPlainText("Encrypted account or portfolio data unavailable.")
            self.history.clear()

    def save(self):
        if QMessageBox.question(self,"Save snapshot","Save a fresh combined valuation locally in encrypted finance history?")==QMessageBox.StandardButton.Yes:
            try:
                save_snapshot(self.ledger_service(),self.portfolio_service())
                self.refresh()
            except Exception:
                self.output.setPlainText("Snapshot could not be saved.")
