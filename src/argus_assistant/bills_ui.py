from datetime import date
from PySide6.QtCore import QDate
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QComboBox,QDateEdit,QPushButton,QListWidget,QMessageBox
from .bills import BillBook,CADENCES,KINDS,due_summary

class BillsPage(QWidget):
    def __init__(self,service):
        super().__init__()
        self.service=service
        self.rows=[]
        layout=QVBoxLayout(self)
        self.status=QLabel("Manual confirmed commitments only. No bank instruction or payment occurs.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.name=QLineEdit()
        self.name.setMaxLength(120)
        self.name.setPlaceholderText("Commitment name")
        self.amount=QLineEdit()
        self.amount.setPlaceholderText("Positive amount")
        self.currency=QComboBox()
        self.currency.addItems(["GBP","USD","EUR"])
        self.kind=QComboBox()
        self.kind.addItems(list(KINDS))
        self.cadence=QComboBox()
        self.cadence.addItems(list(CADENCES))
        self.due=QDateEdit(QDate.currentDate())
        self.due.setDisplayFormat("yyyy-MM-dd")
        self.due.setCalendarPopup(True)
        for widget in (self.name,self.amount,self.currency,self.kind,self.cadence,self.due):
            layout.addWidget(widget)
        add=QPushButton("Save confirmed local commitment")
        add.clicked.connect(self.add)
        layout.addWidget(add)
        self.records=QListWidget()
        layout.addWidget(self.records,1)
        actions=QHBoxLayout()
        for label,fn in (("Load / refresh",self.refresh),("Record selected occurrence paid",self.mark),("Remove selected",self.remove)):
            button=QPushButton(label)
            button.clicked.connect(fn)
            actions.addWidget(button)
        layout.addLayout(actions)

    def book(self):return BillBook(self.service())

    def confirm(self,title,message):
        return QMessageBox.question(self,title,message,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes

    def refresh(self):
        try:
            self.rows=self.book().list()
            self.records.clear()
            today=date.today()
            for row in self.rows:
                text=due_summary(row,today) if row["active"] else f"Completed · {row['name']} · {row['currency']} {row['amount']}"
                self.records.addItem(text+f" · {row['cadence']}")
            self.status.setText(f"{len(self.rows)} recorded commitments · not bank verified")
        except Exception:
            self.rows=[]
            self.records.clear()
            self.status.setText("Encrypted commitment register unavailable.")

    def add(self):
        if not self.confirm("Save manual commitment","Save this local payment reminder? No bank request will be made."):return
        try:
            self.book().add(self.name.text(),self.currency.currentText(),self.amount.text(),self.due.date().toString("yyyy-MM-dd"),self.cadence.currentText(),self.kind.currentText(),True)
            self.name.clear()
            self.amount.clear()
            self.refresh()
        except Exception:self.status.setText("Invalid commitment or encrypted vault unavailable.")

    def selected(self):
        i=self.records.currentRow()
        return self.rows[i] if 0<=i<len(self.rows) else None

    def mark(self):
        row=self.selected()
        if row is None or not row["active"]:return
        if not self.confirm("Record manual payment",f"Mark only the occurrence due {row['due']} as paid? Repeating commitments advance one period. No transaction or payment is created."):return
        try:
            self.book().mark_paid(row["id"],row["due"],True)
            self.refresh()
        except Exception:self.status.setText("Could not update commitment. Refresh and retry.")

    def remove(self):
        row=self.selected()
        if row is None:return
        if not self.confirm("Remove commitment","Remove this local commitment? Recorded bank transactions are unaffected."):return
        try:
            self.book().remove(row["id"],True)
            self.refresh()
        except Exception:self.status.setText("Could not remove commitment.")
