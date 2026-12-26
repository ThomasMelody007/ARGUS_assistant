from PySide6.QtCore import Qt,QTime
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QComboBox,QTimeEdit,QPushButton,QListWidget,QListWidgetItem,QMessageBox
from .timetable import Timetable
from .security import Credentials

DAYS=("Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday")

class TimetablePage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.table=None
        layout=QVBoxLayout(self)
        self.status=QLabel("Recurring weekly timetable · local clock times, no external calendar sync.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.title=QLineEdit()
        self.title.setPlaceholderText("Class, lecture or recurring event")
        self.location=QLineEdit()
        self.location.setPlaceholderText("Location (optional)")
        layout.addWidget(self.title)
        layout.addWidget(self.location)
        form=QHBoxLayout()
        self.day=QComboBox()
        self.day.addItems(DAYS)
        self.start=QTimeEdit(QTime(9,0))
        self.end=QTimeEdit(QTime(10,0))
        for w in (self.day,self.start,self.end):
            form.addWidget(w)
        self.start.setDisplayFormat("HH:mm")
        self.end.setDisplayFormat("HH:mm")
        layout.addLayout(form)
        for label,callback in [("Add weekly event",self.add),("Load / refresh",self.refresh)]:
            button=QPushButton(label)
            button.clicked.connect(callback)
            layout.addWidget(button)
        self.rows=QListWidget()
        layout.addWidget(self.rows,1)
        delete=QPushButton("Delete selected weekly event")
        delete.clicked.connect(self.remove)
        layout.addWidget(delete)

    def service(self):
        if self.table is None:
            self.table=Timetable(self.runtime.config.root/"timetable.db",Credentials())
        return self.table

    def add(self):
        try:
            self.service().add(self.title.text(),self.day.currentIndex(),self.start.time().toString("HH:mm"),self.end.time().toString("HH:mm"),self.location.text())
            self.title.clear()
            self.location.clear()
            self.refresh()
        except Exception:
            self.status.setText("Could not save event. Check title, end time and secure storage.")

    def refresh(self):
        try:
            rows=self.service().list()
            self.rows.clear()
            for row in rows:
                item=QListWidgetItem(f"{DAYS[row['weekday']]} · {row['start']}–{row['end']} · {row['title']}"+(f" · {row['location']}" if row["location"] else ""))
                item.setData(Qt.ItemDataRole.UserRole,row["id"])
                self.rows.addItem(item)
            self.status.setText(f"{len(rows)} recurring weekly event(s).")
        except Exception:
            self.status.setText("Encrypted timetable unavailable.")

    def remove(self):
        current=self.rows.currentItem()
        if current and QMessageBox.question(self,"Delete weekly event","Remove the selected recurring event?")==QMessageBox.StandardButton.Yes:
            try:
                self.service().remove(current.data(Qt.ItemDataRole.UserRole))
                self.refresh()
            except Exception:
                self.status.setText("Unable to delete event.")
