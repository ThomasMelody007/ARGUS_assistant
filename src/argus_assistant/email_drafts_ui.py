from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QPlainTextEdit,
    QListWidget,QListWidgetItem,QPushButton,QMessageBox,QApplication)
from .email_drafts import EmailDrafts,draft_prompt
from .security import Credentials


class EmailDraftPage(QWidget):
    def __init__(self,runtime,local_chat,service=None):
        super().__init__()
        self.runtime,self.local_chat,self.drafts=runtime,local_chat,service
        self.records,self.ident={},None
        layout=QVBoxLayout(self)
        self.status=QLabel("Local email drafts only. No mailbox connected; ARGUS cannot send email.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        preview=QPushButton("Read local email (.eml)")
        preview.clicked.connect(self.open_email)
        layout.addWidget(preview)
        self.rows=QListWidget()
        self.rows.setAccessibleName("Saved local email drafts")
        self.rows.currentItemChanged.connect(self.select)
        layout.addWidget(self.rows)
        self.recipient=QLineEdit()
        self.recipient.setPlaceholderText("Recipient (optional; field omitted from AI prompt)")
        self.recipient.setMaxLength(500)
        self.subject=QLineEdit()
        self.subject.setPlaceholderText("Subject")
        self.subject.setMaxLength(200)
        self.body=QPlainTextEdit()
        self.body.setPlaceholderText("Email body")
        for widget in (self.recipient,self.subject,self.body):
            layout.addWidget(widget)
        actions=QHBoxLayout()
        for title,fn in (("Load / refresh",self.refresh),("New draft",self.clear_form),("Save draft",self.save),("Delete selected",self.remove)):
            button=QPushButton(title)
            button.clicked.connect(fn)
            actions.addWidget(button)
        layout.addLayout(actions)
        self.purpose=QLineEdit()
        self.purpose.setPlaceholderText("Describe the email or revision you want (optional)")
        self.purpose.setMaxLength(1000)
        layout.addWidget(self.purpose)
        prepare=QPushButton("Prepare local AI drafting prompt")
        prepare.clicked.connect(self.prepare)
        layout.addWidget(prepare)
        copy=QPushButton("Copy draft subject and body")
        copy.clicked.connect(self.copy)
        layout.addWidget(copy)

    def open_email(self):
        from .email_import_ui import EmailImportDialog
        dialog=EmailImportDialog(self.runtime,self.local_chat,self)
        dialog.exec()
        dialog.deleteLater()

    def service(self):
        if self.drafts is None:
            self.drafts=EmailDrafts(self.runtime.config.root/'email-drafts.db',Credentials())
        return self.drafts

    def refresh(self):
        try:
            rows=self.service().list()
        except Exception:
            self.status.setText("Encrypted email drafts unavailable.")
            return
        self.clear_form()
        self.records={r['id']:r for r in rows}
        self.rows.clear()
        for row in rows:
            item=QListWidgetItem(row['subject'])
            item.setData(Qt.ItemDataRole.UserRole,row['id'])
            self.rows.addItem(item)
        self.status.setText(f"{len(rows)} local draft(s); no provider connected.")

    def clear_form(self):
        self.ident=None
        self.rows.setCurrentRow(-1)
        for w in (self.recipient,self.subject,self.body,self.purpose): w.clear()

    def select(self,current,previous=None):
        if current:
            row=self.records[current.data(Qt.ItemDataRole.UserRole)]
            self.ident=row['id']
            self.recipient.setText(row['recipient'])
            self.subject.setText(row['subject'])
            self.body.setPlainText(row['body'])
            self.purpose.clear()

    def save(self):
        try:
            self.service().save(self.recipient.text(),self.subject.text(),self.body.toPlainText(),self.ident)
            self.refresh()
            self.status.setText("Draft saved locally. Nothing sent.")
        except Exception:
            self.status.setText("Could not save draft. Subject required; body limited to 12,000 characters.")

    def remove(self):
        if self.ident and QMessageBox.question(self,"Delete draft","Delete this local draft?")==QMessageBox.StandardButton.Yes:
            try:
                self.service().remove(self.ident)
                self.refresh()
            except Exception:
                self.status.setText("Could not delete draft.")

    def prepare(self):
        try:
            prompt=draft_prompt(self.subject.text(),self.body.toPlainText(),self.purpose.text())
        except ValueError:
            self.status.setText("Describe the requested draft or edit. Existing body limit: 5,000 characters.")
            return
        if QMessageBox.question(self,"Prepare local AI prompt","Place your subject, body and revision request into the local chat editor? Nothing is submitted automatically.")==QMessageBox.StandardButton.Yes:
            self.local_chat(prompt)

    def copy(self):
        if QMessageBox.question(self,"Copy draft","Copy subject and body to the Windows clipboard? Other applications may read clipboard content.")==QMessageBox.StandardButton.Yes:
            QApplication.clipboard().setText(f"Subject: {self.subject.text()}\n\n{self.body.toPlainText()}")
            self.status.setText("Draft copied. Nothing sent.")
