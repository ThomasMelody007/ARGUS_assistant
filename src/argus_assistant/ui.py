from PySide6.QtCore import Qt, QDateTime, QTimer
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QListWidget,
    QStackedWidget, QFrame, QPushButton, QComboBox, QScrollArea, QListWidgetItem,
)
from . import __version__

SECTIONS = {
    "Dashboard": "Your personal intelligence system",
    "AI Chat": "Local and cloud AI conversations",
    "Voice Assistant": "Hands-free interaction",
    "Daily Briefing": "Personal intelligence summaries",
    "Finance": "Accounts, transactions and budgets",
    "Investments": "Portfolio monitoring",
    "Global Intelligence": "OSIRIS and global data",
    "Research": "Documents and source-grounded research",
    "Coding": "Project and development tools",
    "Calendar": "Events and timetable",
    "Tasks": "Reminders and priorities",
    "System": "Hardware and system monitoring",
    "Automations": "Approved workflows",
    "Memory": "Personal knowledge",
    "Agents": "Specialist assistants",
    "Skills Marketplace": "Extensions",
    "Integrations": "Connected services",
    "Settings": "Application preferences",
}

def stylesheet(theme):
    dark = theme == "dark"
    bg, surface, fg, muted, border = (
        ("#10141c", "#18212c", "#edf4f8", "#9baebd", "#2a3845") if dark
        else ("#f2f5f7", "#ffffff", "#15232d", "#516675", "#cbd7dd")
    )
    return f"""
    QWidget {{ background: {bg}; color: {fg}; font-family: 'Segoe UI'; font-size: 13px; }}
    QFrame#panel, QListWidget, QComboBox {{ background: {surface}; border: 1px solid {border}; border-radius: 10px; }}
    QLabel {{ background: transparent; }}
    QLabel#title {{ font-size: 28px; font-weight: 700; }}
    QLabel#brand {{ font-size: 20px; font-weight: 800; color: #18a98c; }}
    QLabel#muted {{ color: {muted}; }}
    QLabel#value {{ font-size: 23px; font-weight: 600; }}
    QListWidget {{ padding: 6px; outline: none; }}
    QListWidget::item {{ padding: 9px 12px; border-radius: 6px; }}
    QListWidget::item:selected {{ background: #167c6a; color: white; }}
    QPushButton {{ background: #167c6a; border: none; border-radius: 7px; padding: 9px 14px; color: white; font-weight: 600; }}
    QPushButton:hover {{ background: #208c78; }}
    QPushButton:disabled {{ background: {border}; color: {muted}; }}
    QComboBox {{ padding: 8px; }}
    QScrollArea {{ border: none; }}
    """

def label(text, role=None):
    result = QLabel(text)
    if role:
        result.setObjectName(role)
    result.setWordWrap(True)
    return result

def panel(title, value, detail):
    frame = QFrame()
    frame.setObjectName("panel")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 18, 18, 18)
    layout.addWidget(label(title, "muted"))
    layout.addWidget(label(value, "value"))
    layout.addWidget(label(detail, "muted"))
    return frame

class MainWindow(QMainWindow):
    def __init__(self, runtime):
        super().__init__()
        self.runtime = runtime
        self.setWindowTitle("ARGUS Assistant")
        self.resize(1180, 760)
        self.setMinimumSize(760, 500)
        root = QWidget()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(18, 18, 18, 18)
        outer.setSpacing(22)
        sidebar = QWidget()
        sidebar.setFixedWidth(214)
        nav_layout = QVBoxLayout(sidebar)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.addWidget(label("ARGUS", "brand"))
        nav_layout.addWidget(label("ASSISTANT", "muted"))
        self.nav = QListWidget()
        self.nav.setAccessibleName("Main navigation")
        for section in SECTIONS:
            self.nav.addItem(QListWidgetItem(section))
        nav_layout.addWidget(self.nav, 1)
        nav_layout.addWidget(label(f"Development build  ·  {__version__}", "muted"))
        outer.addWidget(sidebar)
        self.stack = QStackedWidget()
        outer.addWidget(self.stack, 1)
        for section, description in SECTIONS.items():
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            page = QWidget()
            body = QVBoxLayout(page)
            body.setContentsMargins(8, 8, 14, 8)
            body.setSpacing(16)
            body.addWidget(label(section, "title"))
            body.addWidget(label(description, "muted"))
            if section == "Dashboard":
                self.clock = label("", "value")
                body.addWidget(self.clock)
                body.addWidget(panel("Application", "Local workspace", "Data stored on this device."))
                body.addWidget(panel("AI providers", "Not configured", "AI integration is a future milestone."))
                body.addWidget(panel("Connected services", "None connected", "External data is not yet available."))
            elif section == "Settings":
                body.addWidget(label("Appearance"))
                self.theme = QComboBox()
                self.theme.setAccessibleName("Colour theme")
                self.theme.addItems(["dark", "light"])
                self.theme.setCurrentText(runtime.config.theme())
                self.theme.currentTextChanged.connect(self.change_theme)
                body.addWidget(self.theme)
                body.addWidget(label("Local data directory", "muted"))
                body.addWidget(label(str(runtime.config.root)))
            else:
                body.addWidget(panel("Availability", "Planned", "This feature is not implemented in this build."))
            body.addStretch(1)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.nav.setCurrentRow(0)
        self.setStyleSheet(stylesheet(runtime.config.theme()))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        self.timer.start(1000)
        self.update_clock()

    def update_clock(self):
        self.clock.setText(QDateTime.currentDateTime().toString("dddd, d MMMM yyyy  ·  HH:mm:ss"))

    def change_theme(self, theme):
        self.runtime.config.set_theme(theme)
        self.setStyleSheet(stylesheet(theme))
