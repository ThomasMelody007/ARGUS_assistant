from PySide6.QtCore import QDate,Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QLabel,QDateEdit,QLineEdit,
                               QCheckBox,QPushButton,QPlainTextEdit)
from datetime import date
from .reconciliation import compare_statement


class ReconciliationDialog(QDialog):
    def __init__(self,ledger,account_id,currency,parent=None):
        super().__init__(parent)
        self.ledger,self.account_id,self.currency=ledger,account_id,currency
        self.setWindowTitle('ARGUS · Statement closing-balance comparison')
        self.resize(620,430)
        layout=QVBoxLayout(self)
        guidance=QLabel(f'Compare a manually entered posted closing balance in {currency} to the selected ledger account. '
                        'The opening balance is undated: confirm it predates the recorded transactions and is appropriate for the closing date. '
                        'Nothing is sent, written or adjusted. A zero difference does not establish transaction-level reconciliation.')
        guidance.setWordWrap(True)
        guidance.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(guidance)
        self.day=QDateEdit(QDate.currentDate())
        self.day.setCalendarPopup(True)
        self.day.setDisplayFormat('yyyy-MM-dd')
        self.day.setMaximumDate(QDate.currentDate())
        self.day.setAccessibleName('Statement closing date')
        layout.addWidget(QLabel('Statement closing date'))
        layout.addWidget(self.day)
        self.balance=QLineEdit()
        self.balance.setPlaceholderText(f'Signed posted closing balance ({currency})')
        self.balance.setAccessibleName('Statement closing balance')
        self.balance.setMaxLength(32)
        layout.addWidget(self.balance)
        self.review=QCheckBox('I have checked the account, currency, opening balance and statement date.')
        layout.addWidget(self.review)
        self.run=QPushButton('Compare locally')
        self.run.clicked.connect(self.compare)
        layout.addWidget(self.run)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.day.dateChanged.connect(self.invalidate)
        self.balance.textChanged.connect(self.invalidate)

    def invalidate(self,*_):
        self.review.setChecked(False)
        self.output.clear()

    def compare(self):
        self.output.clear()
        if not self.review.isChecked():
            self.output.setPlainText('Confirm account and statement details first.')
            return
        self.review.setChecked(False)
        try:
            row=compare_statement(self.ledger,self.account_id,date.fromisoformat(self.day.date().toString('yyyy-MM-dd')),
                                  self.currency,self.balance.text(),approved=True)
        except (ValueError,TypeError):
            self.output.setPlainText('Invalid closing balance, date or account currency.')
            return
        except Exception:
            self.output.setPlainText('Encrypted ledger data unavailable.')
            return
        c=row.currency
        self.output.setPlainText('\n'.join((f'Closing date: {row.as_of}',f'Undated recorded opening: {c} {row.opening:,.2f}',
             f'Recorded net movement: {c} {row.recorded_net:,.2f} ({row.included} rows)',
             f'Recorded balance: {c} {row.recorded:,.2f}',f'Entered closing balance: {c} {row.statement:,.2f}',
             f'Difference (statement minus recorded): {c} {row.difference:,.2f}',f'Later-dated rows excluded: {row.excluded_later}',
             'Balances match at entered date; individual transactions not verified.' if not row.difference else 'Difference remains; review missing, duplicated or incorrectly dated entries.',
             'No ledger changes made.')))

    def done(self,result):
        self.balance.clear()
        self.output.clear()
        super().done(result)
