from PySide6.QtCore import Qt, QDateTime, QTimer
from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QListWidget,
    QStackedWidget, QFrame, QPushButton, QComboBox, QScrollArea, QListWidgetItem,
    QSystemTrayIcon, QMenu, QStyle, QDialog, QCheckBox, QPlainTextEdit, QTabWidget,
)
from . import __version__
from .fonts import apply_application_font
from .chat_ui import ChatPage
from .archive_ui import ArchivePage
from .cloud_ui import CloudPage
from .memory_ui import MemoryPage
from .system_ui import SystemPage
from .computer_ui import ComputerPage
from .file_search_ui import FileSearchPage
from .voice_ui import VoicePage
from .planner_ui import PlannerPage
from .reminders_ui import RemindersPage
from .habits_ui import HabitsPage
from .timetable_ui import TimetablePage
from .planner import Planner
from .security import Credentials
from .briefing_ui import BriefingPage
from .research_ui import ResearchPage
from .web_research_ui import WebResearchPage
from .coding_ui import CodingPage
from .finance_ui import FinancePage
from .budget_ui import BudgetPage
from .recurring_ui import RecurringPage
from .osiris_ui import IntelligencePage
from .investments_ui import InvestmentsPage
from .portfolio_ui import PortfolioTrackingPage
from .integration_ui import IntegrationsPage
from .agents_ui import AgentsPage
from .automation_ui import AutomationPage, SkillPage
from .audit import recent_activity
from .backup_ui import BackupPage
from .lock_ui import LockDialog, configure_pin, disable_pin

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

def stylesheet(theme, font_family="Open Sans"):
    dark = theme == "dark"
    bg, surface, fg, muted, border = (
        ("#10141c", "#18212c", "#edf4f8", "#9baebd", "#2a3845") if dark
        else ("#f2f5f7", "#ffffff", "#15232d", "#516675", "#cbd7dd")
    )
    return f"""
    QWidget {{ background: {bg}; color: {fg}; font-family: '{font_family}'; font-size: 13px; }}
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
        self.font_family = apply_application_font()
        self.runtime = runtime
        self._locked = False
        self._lock_dialog = None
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
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav.setTextElideMode(Qt.TextElideMode.ElideRight)
        for section in SECTIONS:
            self.nav.addItem(QListWidgetItem(section))
        nav_layout.addWidget(self.nav, 1)
        nav_layout.addWidget(label(f"Development build  ·  {__version__}", "muted"))
        outer.addWidget(sidebar)
        self.dashboard_cards = {}
        self.chat_page = None
        self.voice_page = None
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
                for key, title, value, detail in [
                    ("workspace", "Application", "Local workspace", "Data stored on this device."),
                    ("ai", "AI providers", "Not configured", "Open AI Chat to connect to a local Ollama model."),
                    ("connections", "Connected services", "None connected", "External data is not yet available."),
                ]:
                    card = panel(title, value, detail)
                    self.dashboard_cards[key] = card
                    body.addWidget(card)
                    card.setVisible(runtime.config.dashboard_card(key))
                quick = QPushButton("Quick access")
                quick.clicked.connect(self.show_quick)
                body.addWidget(quick)
            elif section == "AI Chat":
                self.chat_page = ChatPage(runtime)
                self.cloud_page = CloudPage(runtime)
                ai_tabs = QTabWidget()
                ai_tabs.addTab(self.chat_page, "Local Ollama")
                ai_tabs.addTab(self.cloud_page, "Optional cloud")
                ai_tabs.addTab(ArchivePage(runtime,self.chat_page,lambda:ai_tabs.setCurrentIndex(0)), "Local archives")
                self.ai_tabs = ai_tabs
                body.addWidget(ai_tabs, 1)
            elif section == "Voice Assistant":
                self.voice_page = VoicePage(runtime, self.use_voice_text)
                body.addWidget(self.voice_page, 1)
            elif section == "Automations":
                self.automation_page = AutomationPage(runtime)
                body.addWidget(self.automation_page, 1)
            elif section == "Skills Marketplace":
                body.addWidget(SkillPage(runtime, self.automation_page.refresh), 1)
            elif section == "Agents":
                self.agents_page = AgentsPage(runtime)
                body.addWidget(self.agents_page, 1)
            elif section == "Integrations":
                body.addWidget(IntegrationsPage(), 1)
            elif section == "Global Intelligence":
                body.addWidget(IntelligencePage(runtime), 1)
            elif section == "Investments":
                invest_tabs = QTabWidget()
                invest_page = InvestmentsPage(runtime)
                invest_tabs.addTab(invest_page, "Portfolio & projections")
                invest_tabs.addTab(PortfolioTrackingPage(invest_page.service), "Watchlist & history")
                body.addWidget(invest_tabs, 1)
            elif section == "Finance":
                finance_tabs = QTabWidget()
                finance_page = FinancePage(runtime)
                finance_tabs.addTab(finance_page, "Accounts & transactions")
                finance_tabs.addTab(BudgetPage(finance_page.service), "Budgets & goals")
                finance_tabs.addTab(RecurringPage(finance_page.service), "Recurring payments")
                body.addWidget(finance_tabs, 1)
            elif section == "Coding":
                body.addWidget(CodingPage(runtime, self.use_voice_text), 1)
            elif section == "Research":
                research_tabs=QTabWidget()
                research_tabs.addTab(ResearchPage(runtime),"Local documents")
                research_tabs.addTab(WebResearchPage(runtime),"Optional web research")
                body.addWidget(research_tabs,1)
            elif section == "Daily Briefing":
                body.addWidget(BriefingPage(runtime, self.open_voice_text), 1)
            elif section == "Calendar":
                calendar_tabs = QTabWidget()
                calendar_tabs.addTab(PlannerPage(runtime, "event"), "Calendar")
                calendar_tabs.addTab(TimetablePage(runtime), "Weekly timetable")
                body.addWidget(calendar_tabs, 1)
            elif section == "Tasks":
                planner_tabs = QTabWidget()
                planner_tabs.addTab(PlannerPage(runtime, "task"), "Tasks")
                planner_tabs.addTab(PlannerPage(runtime, "note"), "Personal notes")
                planner_tabs.addTab(HabitsPage(runtime), "Habits")
                planner_tabs.addTab(RemindersPage(runtime, lambda: Planner(runtime.config.root / "planner.db", Credentials()), self.notify), "Reminders")
                body.addWidget(planner_tabs, 1)
            elif section == "System":
                system_tabs = QTabWidget()
                system_tabs.addTab(SystemPage(runtime), "Monitoring")
                system_tabs.addTab(ComputerPage(runtime), "Computer utilities")
                system_tabs.addTab(FileSearchPage(runtime), "File search")
                body.addWidget(system_tabs, 1)
            elif section == "Memory":
                body.addWidget(MemoryPage(runtime,context_callback=self.use_voice_text), 1)
            elif section == "Settings":
                body.addWidget(label("Appearance"))
                self.theme = QComboBox()
                self.theme.setAccessibleName("Colour theme")
                self.theme.addItems(["dark", "light"])
                self.theme.setCurrentText(runtime.config.theme())
                self.theme.currentTextChanged.connect(self.change_theme)
                body.addWidget(self.theme)
                body.addWidget(label("Dashboard cards"))
                for key, title in [("workspace", "Local workspace"), ("ai", "AI provider status"), ("connections", "Connected services")]:
                    toggle = QCheckBox(title)
                    toggle.setChecked(runtime.config.dashboard_card(key))
                    toggle.toggled.connect(lambda checked, key=key: self.set_card_visibility(key, checked))
                    body.addWidget(toggle)
                body.addWidget(label("Local data directory", "muted"))
                body.addWidget(label(str(runtime.config.root)))
                body.addWidget(label("Privacy and local activity"))
                external = QCheckBox("Allow optional external provider requests")
                external.setChecked(runtime.config.external_allowed())
                external.toggled.connect(runtime.config.set_external_allowed)
                body.addWidget(external)
                body.addWidget(label("Off by default. New OpenAI, hosted OSIRIS and weather requests are blocked while disabled. Local services and already-started operations are unaffected."))
                body.addWidget(label("Microphone recording requires a manual start. No camera is accessed. Local AI requires confirmation that Ollama cloud features are disabled. External OSIRIS requests require a manual start."))
                audit = QPlainTextEdit()
                audit.setReadOnly(True)
                audit.setPlaceholderText("No activity loaded")
                refresh_audit = QPushButton("Load recent application activity")
                def load_audit():
                    try:
                        audit.setPlainText("\n".join(recent_activity(runtime.config.root)) or "No activity recorded")
                    except OSError:
                        audit.setPlainText("Activity unavailable")
                refresh_audit.clicked.connect(load_audit)
                body.addWidget(refresh_audit)
                body.addWidget(audit)
                body.addWidget(BackupPage(runtime))
                privacy_pin=QPushButton("Set or change workspace privacy PIN")
                privacy_pin.clicked.connect(lambda:configure_pin(self,runtime.config))
                body.addWidget(privacy_pin)
                lock_now=QPushButton("Lock workspace")
                lock_now.clicked.connect(self.lock_workspace)
                body.addWidget(lock_now)
                remove_pin=QPushButton("Disable workspace privacy PIN")
                remove_pin.clicked.connect(lambda:disable_pin(self,runtime.config))
                body.addWidget(remove_pin)
            else:
                body.addWidget(panel("Availability", "Planned", "This feature is not implemented in this build."))
            body.addStretch(1)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.nav.setCurrentRow(0)
        self.setStyleSheet(stylesheet(runtime.config.theme(),self.font_family))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        self.timer.start(1000)
        self.update_clock()
        self.statusBar().showMessage("Local workspace ready")
        self._quick = None
        self._tray = None
        self._shortcuts = []
        for sequence, callback in [("Ctrl+1", lambda: self.nav.setCurrentRow(0)), ("Ctrl+,", lambda: self.nav.setCurrentRow(len(SECTIONS)-1)), ("Ctrl+K", self.show_quick)]:
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.activated.connect(callback)
            self._shortcuts.append(shortcut)
        self.setup_tray()
        if runtime.config.privacy_lock_enabled():
            self.centralWidget().hide()
            QTimer.singleShot(0,self.lock_workspace)

    def notify(self, message):
        self.statusBar().showMessage(message, 15000)
        if self._tray is not None and QSystemTrayIcon.supportsMessages():
            self._tray.showMessage("ARGUS Assistant", message)

    def setup_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self._tray = QSystemTrayIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon), self)
        self._tray.setToolTip("ARGUS Assistant")
        menu = QMenu(self)
        show = menu.addAction("Open ARGUS")
        show.triggered.connect(self.restore_window)
        quick = menu.addAction("Quick access")
        quick.triggered.connect(self.show_quick)
        hide = menu.addAction("Hide window")
        hide.triggered.connect(self.hide)
        quit_action = menu.addAction("Exit")
        quit_action.triggered.connect(self.close)
        self._tray.setContextMenu(menu)
        self._tray.activated.connect(lambda reason: self.restore_window() if reason == QSystemTrayIcon.ActivationReason.DoubleClick else None)
        self._tray.show()

    def lock_workspace(self):
        if self._locked:
            if self._lock_dialog:
                self._lock_dialog.raise_()
            return
        if not self.runtime.config.privacy_lock_enabled():
            self.statusBar().showMessage("Configure a privacy PIN first.",4000)
            self.centralWidget().show()
            return
        self._locked=True
        if self._quick is not None:
            self._quick.hide()
        self.centralWidget().hide()
        self._lock_dialog=LockDialog(self)
        self._lock_dialog.accepted.connect(self.unlock_workspace)
        self._lock_dialog.open()

    def unlock_workspace(self):
        self._locked=False
        self.centralWidget().show()
        self._lock_dialog=None

    def restore_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()
        if self._locked and self._lock_dialog:
            self._lock_dialog.raise_()

    def show_quick(self):
        if self._locked:
            self.restore_window()
            return
        if self._quick is None:
            self._quick = QDialog(self, Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
            self._quick.setWindowTitle("ARGUS · Quick access")
            layout = QVBoxLayout(self._quick)
            layout.addWidget(label("Quick access", "title"))
            for name in ("Dashboard", "AI Chat", "Daily Briefing", "System", "Settings"):
                button = QPushButton(name)
                button.clicked.connect(lambda checked=False, name=name: self.open_section(name))
                layout.addWidget(button)
            self._quick.resize(320, 300)
        self._quick.show()
        self._quick.raise_()

    def open_section(self, name):
        self.restore_window()
        if self._locked:
            return
        self.nav.setCurrentRow(list(SECTIONS).index(name))
        if self._quick is not None:
            self._quick.hide()

    def set_card_visibility(self, key, checked):
        self.runtime.config.set_dashboard_card(key, checked)
        self.dashboard_cards[key].setVisible(checked)
        self.statusBar().showMessage("Dashboard preferences saved", 3000)

    def open_voice_text(self, text):
        if self.voice_page is not None:
            self.voice_page.text.setPlainText(text)
            self.open_section("Voice Assistant")

    def use_voice_text(self, text):
        if self.chat_page is not None:
            self.ai_tabs.setCurrentIndex(0)
            self.chat_page.prompt.setPlainText(text)
            self.open_section("AI Chat")

    def closeEvent(self, event):
        if self._lock_dialog is not None:
            self._lock_dialog.done(QDialog.DialogCode.Rejected)
        self.cloud_page.cancel.set()
        self.agents_page.cancel.set()
        self.automation_page.cancel.set()
        if self.voice_page is not None:
            self.voice_page.cancel.set()
            self.voice_page.stop_speech()
        if self.chat_page is not None:
            self.chat_page.cancel.set()
        if self._tray is not None:
            self._tray.hide()
        if self._quick is not None:
            self._quick.close()
        super().closeEvent(event)

    def update_clock(self):
        self.clock.setText(QDateTime.currentDateTime().toString("dddd, d MMMM yyyy  ·  HH:mm:ss"))

    def change_theme(self, theme):
        self.runtime.config.set_theme(theme)
        self.setStyleSheet(stylesheet(theme,self.font_family))
        self.statusBar().showMessage("Theme saved", 3000)
