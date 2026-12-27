from PySide6.QtCore import QTimer,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QComboBox,QLineEdit,QPushButton,QPlainTextEdit,QMessageBox
from .volume_ui import VolumeDialog
from .selected_app import SelectedApp
from .selected_app_ui import SelectedAppDialog
from .computer import APPS,TrackedUtilities,website_url,processes,SETTINGS_PAGES,open_settings

class ComputerPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.future=None
        self.utilities=TrackedUtilities()
        self.selected_app=SelectedApp()
        layout=QVBoxLayout(self)
        self.status=QLabel("Explicit Windows utilities and read-only process information. No shell commands.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.apps=QComboBox()
        self.apps.addItems(list(APPS))
        layout.addWidget(self.apps)
        launch=QPushButton("Open selected Windows utility")
        launch.clicked.connect(self.launch)
        utility_row=QHBoxLayout()
        utility_row.addWidget(launch)
        close=QPushButton('Request close')
        close.clicked.connect(self.close_utility)
        utility_row.addWidget(close)
        layout.addLayout(utility_row)
        custom=QPushButton("Open a selected local application")
        custom.clicked.connect(self.open_selected)
        layout.addWidget(custom)
        settings_row=QHBoxLayout()
        self.settings_pages=QComboBox()
        self.settings_pages.addItems(list(SETTINGS_PAGES))
        self.settings_pages.setAccessibleName("Windows Settings page")
        settings_row.addWidget(self.settings_pages,1)
        settings=QPushButton("Open Settings")
        settings.clicked.connect(self.settings)
        settings_row.addWidget(settings)
        layout.addLayout(settings_row)
        volume=QPushButton('Control default output volume')
        volume.clicked.connect(self.volume)
        layout.addWidget(volume)
        power=QPushButton("Review or change Windows power plan")
        power.clicked.connect(self.power_plan)
        layout.addWidget(power)
        self.url=QLineEdit()
        self.url.setPlaceholderText("https://example.com")
        layout.addWidget(self.url)
        website=QPushButton("Open website in default browser")
        website.clicked.connect(self.website)
        layout.addWidget(website)
        self.refresh=QPushButton("List running processes")
        self.refresh.clicked.connect(self.start)
        layout.addWidget(self.refresh)
        review=QPushButton("Review running applications / normal close")
        review.clicked.connect(self.review_processes)
        layout.addWidget(review)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.setInterval(250)

    def launch(self):
        name=self.apps.currentText()
        if QMessageBox.question(self,"Open application",f"Open the Windows {name} utility?")!=QMessageBox.StandardButton.Yes:
            return
        try:
            self.utilities.launch(name,approved=True)
            self.status.setText("Launch requested.")
        except Exception:
            self.status.setText("Windows utility unavailable or a tracked instance is already running.")

    def open_selected(self):
        dialog=SelectedAppDialog(self.selected_app,self)
        dialog.exec()
        dialog.deleteLater()

    def close_utility(self):
        name=self.apps.currentText()
        if QMessageBox.question(self,"Close application",f"Request a normal close for {name} opened by ARGUS? Save any unsaved work if prompted.")!=QMessageBox.StandardButton.Yes:
            return
        try:
            count=self.utilities.close(name,approved=True)
            self.status.setText(f"Close requested for {count} window(s). The application may ask to save work." if count else "No closable window belonging to an ARGUS-launched instance. Close it manually.")
        except Exception:
            self.status.setText("Normal close unavailable. No process was forcibly terminated.")

    def review_processes(self):
        from .process_review_ui import ProcessReviewDialog
        dialog=ProcessReviewDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def volume(self):
        dialog=VolumeDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def power_plan(self):
        from .power_plans_ui import PowerPlanDialog
        dialog=PowerPlanDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def settings(self):
        name=self.settings_pages.currentText()
        if QMessageBox.question(self,"Open Settings",f"Open Windows {name} settings? ARGUS will not change any values.")!=QMessageBox.StandardButton.Yes:
            return
        try:
            open_settings(name,approved=True)
            self.status.setText("Settings page launch requested. Make any changes yourself in Windows.")
        except Exception:
            self.status.setText("This Windows Settings page could not be opened.")

    def website(self):
        try:
            value=website_url(self.url.text().strip())
        except ValueError:
            self.status.setText("Enter a valid HTTPS website without credentials.")
            return
        if QMessageBox.question(self,"Open external website",f"Open {value} in the default browser?")!=QMessageBox.StandardButton.Yes:
            return
        self.status.setText("Browser launch requested." if QDesktopServices.openUrl(QUrl(value)) else "Browser launch unavailable.")

    def start(self):
        if self.future is None:
            self.refresh.setEnabled(False)
            self.future=self.runtime.tasks.submit(processes)
            self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():
            return
        try:
            rows=self.future.result()
            self.output.setPlainText("\n".join(f"{r['pid']:>6}  {r['name']}  {r['rss']/1048576:.1f} MiB" if r["rss"] is not None else f"{r['pid']:>6}  {r['name']}  memory unavailable" for r in rows))
            self.status.setText(f"{len(rows)} process(es) sampled · no command lines or environment data.")
        except Exception:
            self.status.setText("Process discovery unavailable.")
        self.future=None
        self.timer.stop()
        self.refresh.setEnabled(True)
