from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QLineEdit,QListWidget,QListWidgetItem,QMessageBox
from .habits import Habits
from .security import Credentials

class HabitsPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.habits=None
        layout=QVBoxLayout(self)
        self.status=QLabel("Local daily habits · manually mark today's completion.")
        layout.addWidget(self.status)
        self.name=QLineEdit()
        self.name.setPlaceholderText("New habit name")
        layout.addWidget(self.name)
        for text,callback in [("Add habit",self.add),("Load / refresh",self.refresh)]:
            button=QPushButton(text)
            button.clicked.connect(callback)
            layout.addWidget(button)
        self.rows=QListWidget()
        layout.addWidget(self.rows,1)
        for text,callback in [("Toggle today's completion",self.toggle),("Delete selected habit and history",self.remove)]:
            button=QPushButton(text)
            button.clicked.connect(callback)
            layout.addWidget(button)

    def service(self):
        if self.habits is None:
            self.habits=Habits(self.runtime.config.root/"habits.db",Credentials())
        return self.habits

    def add(self):
        try:
            self.service().add(self.name.text())
            self.name.clear()
            self.refresh()
        except Exception:
            self.status.setText("Could not save habit securely.")

    def refresh(self):
        try:
            rows=self.service().list()
            self.rows.clear()
            for row in rows:
                item=QListWidgetItem(f"{'Done' if row['today'] else 'Open'} · {row['name']} · streak {row['streak']} days · last 7 days {row['last7']}/7")
                item.setData(Qt.ItemDataRole.UserRole,row["id"])
                self.rows.addItem(item)
            self.status.setText(f"{len(rows)} local habit(s) loaded.")
        except Exception:
            self.status.setText("Encrypted habit records unavailable.")

    def selected(self):
        current=self.rows.currentItem()
        return current.data(Qt.ItemDataRole.UserRole) if current else None

    def toggle(self):
        ident=self.selected()
        if ident:
            try:
                self.service().toggle(ident)
                self.refresh()
            except Exception:
                self.status.setText("Could not update habit.")

    def remove(self):
        ident=self.selected()
        if ident and QMessageBox.question(self,"Delete habit","Delete the selected habit and its completion history?")==QMessageBox.StandardButton.Yes:
            try:
                self.service().remove(ident)
                self.refresh()
            except Exception:
                self.status.setText("Could not delete habit.")
