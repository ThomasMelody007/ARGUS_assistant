from datetime import date
from PySide6.QtCore import QDate
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QLabel,QPushButton,QListWidget,
                               QDialog,QDateEdit,QComboBox,QLineEdit,QMessageBox)
from .recurring import subscription_candidates
from .bills import BillBook,KINDS,CADENCES


class RecurringPage(QWidget):
    def __init__(self,service):
        super().__init__()
        self.service=service
        self.matches=[]
        layout=QVBoxLayout(self)
        self.status=QLabel("Potential weekly, monthly and yearly recurring outflows. Patterns can include ordinary spending and are not verified subscriptions or bank instructions.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        button=QPushButton("Analyse recorded transactions")
        button.clicked.connect(self.refresh)
        layout.addWidget(button)
        self.rows=QListWidget()
        self.rows.setAccessibleName("Recurring payment candidates")
        layout.addWidget(self.rows,1)
        self.review=QPushButton("Review selected candidate as a local commitment")
        self.review.setEnabled(False)
        self.review.clicked.connect(self.review_selected)
        self.rows.currentRowChanged.connect(lambda index:self.review.setEnabled(0<=index<len(self.matches)))
        layout.addWidget(self.review)

    def refresh(self):
        self.matches=[]
        self.rows.clear()
        try:
            ledger=self.service()
            self.matches=subscription_candidates(ledger.transactions(),ledger.accounts())
            for r in self.matches:
                self.rows.addItem(
                    f"{r['description']} · {r['account_name']} · {r['currency']} {r['amount']:,.2f} · {r['cadence']}\n"
                    f"{r['evidence']} recorded outflows · last {r['last']} · "
                    f"{'past estimate' if r['overdue'] else 'next estimate'} {r['next_estimate']}"
                )
            self.status.setText(f"{len(self.matches)} possible recurring pattern(s). Review the actual payment schedule before saving; no bank verification.")
        except Exception:
            self.status.setText("Encrypted transaction records unavailable.")

    def review_selected(self):
        index=self.rows.currentRow()
        if not 0<=index<len(self.matches):return
        row=self.matches[index]
        dialog=QDialog(self)
        dialog.setWindowTitle("Review potential recurring commitment")
        layout=QVBoxLayout(dialog)
        explanation=QLabel(f"Based on {row['evidence']} similar recorded outflows. Check the real due date, amount and classification. Nothing will be paid or sent to a bank.")
        explanation.setWordWrap(True)
        layout.addWidget(explanation)
        name=QLineEdit(row["description"][:120])
        amount=QLineEdit(str(row["amount"]))
        kind=QComboBox()
        kind.addItems(list(KINDS))
        cadence=QComboBox()
        cadence.addItems(list(CADENCES))
        cadence.setCurrentText(row["cadence"])
        due=QDateEdit(QDate.fromString(row["next_estimate"],"yyyy-MM-dd"))
        due.setDisplayFormat("yyyy-MM-dd")
        due.setCalendarPopup(True)
        for text,field in (("Name",name),(f"Amount ({row['currency']})",amount),("Confirm actual payment kind",kind),("Review due date",due),("Confirm actual cadence",cadence)):
            layout.addWidget(QLabel(text))
            layout.addWidget(field)
        save=QPushButton("Confirm and save local commitment")
        save.clicked.connect(dialog.accept)
        layout.addWidget(save)
        if dialog.exec()!=QDialog.DialogCode.Accepted:
            dialog.deleteLater()
            return
        try:
            book=BillBook(self.service())
            # Existing manual commitments may legitimately share a merchant; explicitly review.
            duplicate=any(r["active"] and r["currency"]==row["currency"] and r["name"].casefold()==name.text().strip().casefold() for r in book.list())
            if duplicate and QMessageBox.question(self,"Possible duplicate commitment","A local commitment with this name and currency already exists. Save a separate one anyway?",
                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:
                return
            book.add(name.text(),row["currency"],amount.text(),due.date().toString("yyyy-MM-dd"),cadence.currentText(),kind.currentText(),approved=True)
            self.status.setText("Local commitment saved. No transaction or bank instruction created. Open Confirmed bills to review.")
        except Exception:
            self.status.setText("Commitment not saved; check name, amount and encrypted storage.")
        finally:
            dialog.deleteLater()
