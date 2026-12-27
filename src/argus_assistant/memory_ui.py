from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit,
    QListWidget, QListWidgetItem, QPushButton, QFileDialog, QMessageBox,
)
from .memory import MemoryStore, prepare_context
from .security import Credentials
from .semantic_ui import SemanticControl

class MemoryPage(QWidget):
    def __init__(self, runtime, store=None, context_callback=None):
        super().__init__()
        self.runtime = runtime
        self.store = store
        self.context_callback = context_callback
        self.records = {}
        self.current_id = None
        layout = QVBoxLayout(self)
        self.status = QLabel("Open the encrypted memory store to manage saved information.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        search_row = QHBoxLayout()
        self.query = QLineEdit()
        self.query.setPlaceholderText("Search saved memories")
        search_row.addWidget(self.query)
        load = QPushButton("Load / Search")
        load.clicked.connect(self.refresh)
        self.query.returnPressed.connect(self.refresh)
        search_row.addWidget(load)
        layout.addLayout(search_row)
        self.items = QListWidget()
        self.items.setAccessibleName("Saved memories")
        self.items.currentItemChanged.connect(self.select)
        layout.addWidget(self.items)
        self.title = QLineEdit()
        self.title.setPlaceholderText("Memory title")
        self.category = QLineEdit("Personal")
        self.category.setPlaceholderText("Category")
        self.content = QPlainTextEdit()
        self.content.setPlaceholderText("Information to remember")
        for widget in (self.title, self.category, self.content):
            layout.addWidget(widget)
        controls = QHBoxLayout()
        for text, callback in [("New", self.new), ("Save", self.save), ("Delete", self.delete), ("Export", self.export)]:
            button = QPushButton(text)
            button.clicked.connect(callback)
            controls.addWidget(button)
        layout.addLayout(controls)
        preferences=QPushButton("Personal response preferences")
        preferences.clicked.connect(self.open_preferences)
        layout.addWidget(preferences)
        if context_callback is not None:
            context=QPushButton("Prepare selected memory in local chat")
            context.clicked.connect(self.prepare)
            layout.addWidget(context)
        if runtime is not None:
            self.semantic=SemanticControl(runtime,lambda:[(r["title"],r["content"]) for r in self.records.values()],memory_store=self.get_store)
            layout.addWidget(self.semantic)

    def set_workspace_locked(self,locked):
        if hasattr(self,"semantic"):self.semantic.set_workspace_locked(locked)

    def open_preferences(self):
        from .preferences_ui import PreferencesDialog
        dialog=PreferencesDialog(self.get_store(),self.context_callback,self)
        dialog.exec()
        dialog.deleteLater()
        self.refresh()

    def get_store(self):
        if self.store is None:
            self.store = MemoryStore(self.runtime.config.root / "memory.db", Credentials())
        return self.store

    def refresh(self):
        try:
            rows = self.get_store().list(self.query.text())
        except Exception:
            self.status.setText("Could not open encrypted memories. Check Windows Credential Manager; existing data was not replaced.")
            return
        self.records = {r["id"]: r for r in rows}
        self.items.clear()
        for record in rows:
            item = QListWidgetItem(record["title"] + " · " + record["category"])
            item.setData(256, record["id"])
            self.items.addItem(item)
        self.status.setText(f"{len(rows)} saved memories")

    def select(self, item, previous=None):
        if item is None:
            return
        record = self.records.get(item.data(256))
        if record:
            self.current_id = record["id"]
            self.title.setText(record["title"])
            self.category.setText(record["category"])
            self.content.setPlainText(record["content"])

    def new(self):
        self.items.clearSelection()
        self.current_id = None
        self.title.clear()
        self.category.setText("Personal")
        self.content.clear()

    def save(self):
        try:
            self.current_id = self.get_store().save(self.title.text(), self.content.toPlainText(), self.category.text(), self.current_id)
            self.refresh()
            self.status.setText("Memory saved locally.")
        except ValueError:
            self.status.setText("Enter a valid title and memory content.")
        except Exception:
            self.status.setText("Memory could not be saved securely.")

    def delete(self):
        if self.current_id is None:
            return
        if QMessageBox.question(self, "Delete memory", "Delete the selected memory?") != QMessageBox.StandardButton.Yes:
            return
        try:
            self.get_store().delete(self.current_id)
            self.new()
            self.refresh()
        except Exception:
            self.status.setText("Memory could not be deleted.")

    def export(self):
        if QMessageBox.question(self, "Export memories", "Export all memories as an unencrypted JSON file? Protect the exported file.") != QMessageBox.StandardButton.Yes:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export memories", "argus-memories.json", "JSON (*.json)")
        if path:
            try:
                # Exclusive creation protects existing files from accidental replacement.
                with Path(path).open("x", encoding="utf-8") as stream:
                    stream.write(self.get_store().export())
                self.status.setText("Memory export saved.")
            except Exception:
                self.status.setText("Export failed. Choose a new filename.")


    def prepare(self):
        if self.context_callback is None:
            return
        try:
            prompt=prepare_context(self.title.text(),self.content.toPlainText())
        except ValueError:
            self.status.setText("Choose a memory first.")
            return
        if QMessageBox.question(self,"Prepare local AI context","Copy this memory excerpt into the editable local AI prompt? It will not be sent until you choose Send.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            if self.context_callback(prompt) is False:
                self.status.setText("Local chat could not accept a new memory draft. Check Settings or existing draft.")
