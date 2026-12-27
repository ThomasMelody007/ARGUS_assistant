from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QPushButton,QFileDialog,QMessageBox
from .selected_app import executable_path

class SelectedAppDialog(QDialog):
    def __init__(self,session,parent=None):
        super().__init__(parent)
        self.session=session
        self.setWindowTitle("Open a selected Windows application")
        self.resize(470,220)
        layout=QVBoxLayout(self)
        self.status=QLabel("Choose a trusted local executable yourself. ARGUS never supplies command-line arguments.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.detail=QLabel()
        self.detail.setTextFormat(Qt.TextFormat.PlainText)
        self.detail.setWordWrap(True)
        layout.addWidget(self.detail)
        self.choose=QPushButton("Choose and open .exe")
        self.choose.clicked.connect(self.launch)
        layout.addWidget(self.choose)
        self.close_app=QPushButton("Request normal app closure")
        self.close_app.clicked.connect(self.close_selected)
        layout.addWidget(self.close_app)
        refresh=QPushButton("Refresh tracked application")
        refresh.clicked.connect(self.refresh)
        layout.addWidget(refresh)
        self.refresh()

    def confirm(self,text):
        box=QMessageBox(self)
        box.setWindowTitle("Explicit application approval")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(text)
        box.setStandardButtons(QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        return box.exec()==QMessageBox.StandardButton.Yes

    def refresh(self):
        running=self.session.running()
        self.detail.setText(f"{self.session.path or 'No application selected'}\n"+("Tracked process is running" if running else "No tracked process running"))
        self.choose.setEnabled(not running)
        self.close_app.setEnabled(running)

    def launch(self):
        if self.session.running():return
        path,_=QFileDialog.getOpenFileName(self,"Select a trusted local application","","Windows executable (*.exe)")
        if not path:return
        try:
            path=executable_path(path)
            if not self.confirm(f"Open this executable? Only continue if you trust the program.\n{path}"):return
            self.session.launch(path,approved=True)
            self.status.setText("Launch requested. Some applications delegate to other processes and cannot be closed through ARGUS.")
        except Exception:
            self.status.setText("Could not open selected executable. Choose a regular local .exe that you trust.")
        self.refresh()

    def close_selected(self):
        if not self.session.running():return
        if not self.confirm(f"Request a normal close for {self.session.path}? Save your work if prompted."):return
        try:
            count=self.session.close(approved=True)
            self.status.setText(f"Close requested for {count} window(s)." if count else "No closable window belongs to this process; close it yourself.")
        except Exception:
            self.status.setText("Normal close unavailable. No process was forcibly terminated.")
        self.refresh()
