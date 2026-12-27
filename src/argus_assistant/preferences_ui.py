from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QFormLayout,QLabel,QComboBox,QPushButton,QMessageBox
from .preferences import OPTIONS,read_preferences,save_preferences,preference_context

class PreferencesDialog(QDialog):
    def __init__(self,store,context_callback=None,parent=None):
        super().__init__(parent)
        self.store=store
        self.callback=context_callback
        self.setWindowTitle("Personal response preferences")
        self.resize(480,320)
        layout=QVBoxLayout(self)
        self.status=QLabel("Save only preferences you choose. They stay encrypted locally and are never automatically sent to a model.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        form=QFormLayout()
        self.fields={}
        for name,options in OPTIONS.items():
            combo=QComboBox()
            combo.addItems(["Not set",*options])
            self.fields[name]=combo
            form.addRow(name,combo)
        layout.addLayout(form)
        self.save=QPushButton("Save selected preferences")
        self.save.clicked.connect(self.persist)
        layout.addWidget(self.save)
        self.prepare=QPushButton("Review preferences in local chat")
        self.prepare.clicked.connect(self.handoff)
        self.prepare.setEnabled(context_callback is not None)
        layout.addWidget(self.prepare)
        try:
            existing=read_preferences(store)
            for name,value in existing.items():self.fields[name].setCurrentText(value)
        except Exception:
            self.status.setText("Encrypted preferences could not be opened. Existing records were preserved.")
            self.save.setEnabled(False)
            self.prepare.setEnabled(False)

    def values(self):
        return {name:box.currentText() if box.currentIndex()>0 else None for name,box in self.fields.items()}

    def persist(self):
        try:
            save_preferences(self.store,self.values())
            self.status.setText("Preferences saved locally. Not set clears a previously saved preference.")
        except Exception:
            self.status.setText("Preferences could not be saved securely.")

    def handoff(self):
        try:prompt=preference_context({name:value for name,value in self.values().items() if value is not None})
        except ValueError:
            self.status.setText("Choose a preference first.")
            return
        if self.callback and QMessageBox.question(self,"Review in local chat","Copy the current selections into an editable local chat prompt? Nothing is sent automatically.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            if self.callback(prompt) is not False:
                self.accept()
            else:
                self.status.setText("Local chat could not accept a new draft. Existing drafts are preserved.")
