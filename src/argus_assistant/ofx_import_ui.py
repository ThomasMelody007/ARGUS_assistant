from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QDialog,QFileDialog,QLabel,QMessageBox,QPlainTextEdit,QPushButton,QVBoxLayout
from .ofx_import import read_ofx,import_statement


class OfxImportDialog(QDialog):
    def __init__(self,runtime,ledger,account,currency,auto_category,parent=None):
        super().__init__(parent)
        self.runtime,self.ledger,self.account,self.currency=runtime,ledger,account,currency
        self.auto_category=auto_category
        self.future=self.statement=None
        self.setWindowTitle("ARGUS · OFX 2 statement review")
        self.resize(650,500)
        layout=QVBoxLayout(self)
        self.status=QLabel(f"Select one OFX 2 XML bank or card statement for the selected {currency} account. Check the correct account and dates. Import does not change opening balances or contact a bank.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.choose=QPushButton("Choose statement for preview")
        self.choose.clicked.connect(self.select)
        layout.addWidget(self.choose)
        self.preview=QPlainTextEdit()
        self.preview.setReadOnly(True)
        layout.addWidget(self.preview,1)
        self.commit=QPushButton("Approve transaction import")
        self.commit.clicked.connect(self.save)
        self.commit.setEnabled(False)
        layout.addWidget(self.commit)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def select(self):
        if self.future is not None:return
        path,_=QFileDialog.getOpenFileName(self,"Choose OFX 2 XML statement","","OFX (*.ofx *.qfx *.xml)")
        if not path:return
        self.statement=None
        self.preview.clear()
        self.commit.setEnabled(False)
        self.choose.setEnabled(False)
        self.operation="read"
        self.future=self.runtime.tasks.submit(read_ofx,path)
        self.timer.start()

    def save(self):
        if self.future is not None or self.statement is None:return
        if QMessageBox.question(self,"Approve local import",f"Import {len(self.statement.rows)} posted transactions into the selected {self.currency} account? Duplicate OFX identifiers are skipped. Entries from other formats may overlap; verify your statement first.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        self.choose.setEnabled(False)
        self.commit.setEnabled(False)
        self.operation="save"
        self.future=self.runtime.tasks.submit(import_statement,self.ledger,self.account,self.statement,approved=True,auto_category=self.auto_category)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            result=self.future.result()
            if self.operation=="read":
                if result.currency!=self.currency:raise ValueError("Statement currency does not match the selected account.")
                self.statement=result
                self.preview.setPlainText("\n".join(f"{r.day} · {r.description} · {r.amount:,.2f} {result.currency}" for r in result.rows[:100]))
                self.status.setText(f"{len(result.rows)} posted entries · net {sum(r.amount for r in result.rows):,.2f} {result.currency}. Preview shows first 100. Nothing imported yet.")
                self.commit.setEnabled(bool(result.rows))
            else:
                added,skipped=result
                self.statement=None
                self.preview.clear()
                self.status.setText(f"Imported {added} entries; {skipped} identifiers already recorded. Review account balances.")
                self.parent().refresh()
        except ValueError as exc:self.status.setText(str(exc))
        except Exception:self.status.setText("Statement preview or atomic import failed. Check format and secure storage.")
        self.future=None
        self.timer.stop()
        self.choose.setEnabled(True)

    def done(self,result):
        self.timer.stop()
        self.statement=None
        super().done(result)
