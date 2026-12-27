from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QPushButton,QPlainTextEdit,QMessageBox
from .financial_context import finance_context,investment_context


class FinancialContextDialog(QDialog):
    def __init__(self,runtime,service,kind,callback,parent=None):
        super().__init__(parent)
        self.runtime,self.service,self.kind,self.callback=runtime,service,kind,callback
        self.future=None
        self.setWindowTitle("Local recorded financial questions")
        self.resize(620,460)
        layout=QVBoxLayout(self)
        self.status=QLabel("Generate a minimal aggregate summary for an editable local AI question. No names, transaction descriptions, holding symbols or credentials are copied. Nothing is sent automatically.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.build=QPushButton("Review recorded aggregates")
        self.build.clicked.connect(self.start)
        layout.addWidget(self.build)
        self.preview=QPlainTextEdit()
        self.preview.setReadOnly(True)
        layout.addWidget(self.preview,1)
        self.handoff=QPushButton("Copy reviewed summary to local AI draft")
        self.handoff.setEnabled(False)
        self.handoff.clicked.connect(self.prepare)
        layout.addWidget(self.handoff)
        self.timer=QTimer(self)
        self.timer.setInterval(150)
        self.timer.timeout.connect(self.poll)

    def allowed(self):
        try:return self.runtime.config.memory_permission("draft")
        except Exception:return False

    def start(self):
        if self.future is not None or not self.allowed():
            self.status.setText("Saved context drafts disabled or unavailable in Settings.")
            return
        if QMessageBox.question(self,"Approve local summary","Read the encrypted recorded balances or holdings and prepare only anonymous aggregate values?",
                                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        if not self.allowed():return
        self.preview.clear()
        self.handoff.setEnabled(False)
        self.build.setEnabled(False)
        self.status.setText("Preparing minimal local totals…")
        action=finance_context if self.kind=="finance" else investment_context
        self.future=self.runtime.tasks.submit(lambda:action(self.service(),True))
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            self.preview.setPlainText(self.future.result())
            self.status.setText("Review the exact draft. Nothing has been sent.")
            self.handoff.setEnabled(True)
        except Exception:self.status.setText("Encrypted financial summary unavailable.")
        self.future=None
        self.timer.stop()
        self.build.setEnabled(True)

    def prepare(self):
        if not self.allowed() or not self.preview.toPlainText():return
        if QMessageBox.question(self,"Approve local draft","Copy these reviewed aggregate figures into the editable local AI chat? You must still press Send.",
                                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        if self.callback(self.preview.toPlainText()) is not False:self.accept()
        else:self.status.setText("Local draft not copied. Existing chat draft retained.")

    def done(self,result):
        self.timer.stop()
        super().done(result)
