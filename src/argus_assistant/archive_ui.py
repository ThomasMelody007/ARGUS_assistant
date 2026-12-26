from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QLineEdit,QPushButton,QListWidget,QListWidgetItem,QMessageBox
from .chat_archive import ChatArchive
from .security import Credentials

class ArchivePage(QWidget):
    def __init__(self,runtime,chat,show_chat):
        super().__init__()
        self.runtime=runtime
        self.chat=chat
        self.show_chat=show_chat
        self.archive=None
        layout=QVBoxLayout(self)
        self.status=QLabel("Save local conversations explicitly. Archives stay encrypted on this device and are never automatically shared with cloud AI.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.name=QLineEdit()
        self.name.setPlaceholderText("Archive title")
        layout.addWidget(self.name)
        save=QPushButton("Save current local chat")
        save.clicked.connect(self.save)
        layout.addWidget(save)
        refresh=QPushButton("Load archive list")
        refresh.clicked.connect(self.refresh)
        layout.addWidget(refresh)
        self.records=QListWidget()
        layout.addWidget(self.records,1)
        restore=QPushButton("Restore selected local chat")
        restore.clicked.connect(self.restore)
        layout.addWidget(restore)
        delete=QPushButton("Delete selected archive")
        delete.clicked.connect(self.delete)
        layout.addWidget(delete)

    def service(self):
        if self.archive is None:
            self.archive=ChatArchive(self.runtime.config.root/"chat.db",Credentials())
        return self.archive

    def refresh(self):
        try:
            rows=self.service().list()
            self.records.clear()
            for row in rows:
                item=QListWidgetItem(f"{row['title']} · {row['updated'][:19]} UTC")
                item.setData(Qt.ItemDataRole.UserRole,row["id"])
                self.records.addItem(item)
            self.status.setText(f"{len(rows)} encrypted archive(s).")
        except Exception:
            self.status.setText("Secure archive unavailable.")

    def save(self):
        if self.chat.busy:
            self.status.setText("Wait for local chat generation to finish.")
            return
        try:
            self.service().save(self.name.text(),self.chat.history)
            self.name.clear()
            self.refresh()
        except ValueError:
            self.status.setText("Enter a title and a non-empty local chat within the 19,000-character archive limit.")
        except Exception:
            self.status.setText("Conversation could not be saved securely.")

    def selected(self):
        current=self.records.currentItem()
        return current.data(Qt.ItemDataRole.UserRole) if current else None

    def restore(self):
        ident=self.selected()
        if not ident or self.chat.busy:
            return
        if QMessageBox.question(self,"Restore local conversation","Replace the current unsaved local session with this archive? No request will be sent.")!=QMessageBox.StandardButton.Yes:
            return
        try:
            self.chat.history=self.service().load(ident)
            self.chat.answer=""
            self.chat.render()
            self.chat.status.setText("Archived local conversation restored. Nothing was sent.")
            self.show_chat()
        except Exception:
            self.status.setText("Could not restore encrypted archive.")

    def delete(self):
        ident=self.selected()
        if ident and QMessageBox.question(self,"Delete conversation","Delete this local chat archive?")==QMessageBox.StandardButton.Yes:
            try:
                self.service().delete(ident)
                self.refresh()
            except Exception:
                self.status.setText("Could not delete archive.")
