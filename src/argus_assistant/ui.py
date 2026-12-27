from PySide6.QtCore import Qt, QDateTime, QTimer, QSize
from PySide6.QtGui import QAction, QKeySequence, QShortcut, QIcon
from pathlib import Path
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QListWidget,
    QStackedWidget, QFrame, QPushButton, QComboBox, QScrollArea, QListWidgetItem, QGridLayout,
    QSystemTrayIcon, QMenu, QStyle, QDialog, QCheckBox, QPlainTextEdit, QTabWidget,
)
from . import __version__
from .fonts import apply_application_font
from .dashboard_ui import TelemetryStrip, Horizon, TodayPanel
from .notifications import NotificationCenter
from .chat_ui import ChatPage
from .archive_ui import ArchivePage
from .cloud_ui import CloudPage
from .memory_ui import MemoryPage
from .system_ui import SystemPage
from .computer_ui import ComputerPage
from .application_inventory_ui import ApplicationInventoryPage
from .file_search_ui import FileSearchPage
from .file_management_ui import FileManagementPage
from .voice_ui import VoicePage
from .planner_ui import PlannerPage
from .email_drafts_ui import EmailDraftPage
from .graph_ui import GraphPage
from .public_news_ui import NewsPage
from .travel_ui import TravelPage
from .reminders_ui import RemindersPage
from .habits_ui import HabitsPage
from .goals_ui import GoalsPage
from .timetable_ui import TimetablePage
from .planner import Planner
from .briefing_ui import BriefingPage
from .briefing_history_ui import BriefingHistoryPage
from .weekly_review_ui import WeeklyReviewPage
from .research_ui import ResearchPage
from .knowledge_ui import KnowledgePage
from .document_discovery_ui import DocumentDiscoveryPage
from .web_research_ui import WebResearchPage
from .coding_ui import CodingPage
from .git_status_ui import GitStatusPage
from .finance_ui import FinancePage
from .budget_ui import BudgetPage
from .recurring_ui import RecurringPage
from .bills_ui import BillsPage
from .finance_insights_ui import FinanceInsightsPage, CashFlowPage
from .net_worth_ui import NetWorthPage
from .investments import Portfolio
from .security import Credentials
from .osiris_ui import IntelligencePage
from .investments_ui import InvestmentsPage
from .portfolio_ui import PortfolioTrackingPage
from .portfolio_risk_ui import PortfolioRiskPage
from .integration_ui import IntegrationsPage
from .agents_ui import AgentsPage
from .automation_ui import AutomationPage, SkillPage
from .audit import recent_activity
from .system_monitor import Sampler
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
    "Email drafts": "Local drafting workspace",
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
        ("#0c111c", "#151d2d", "#edf4f8", "#a5b3c9", "#28364c") if dark
        else ("#f2f5f7", "#ffffff", "#15232d", "#516675", "#cbd7dd")
    )
    return f"""
    QWidget {{ background: {bg}; color: {fg}; font-family: '{font_family}'; font-size: 13px; }}
    QFrame#panel, QListWidget, QComboBox {{ background: {surface}; border: 1px solid {border}; border-radius: 10px; }}
    QFrame#hero {{ background: {surface}; border: 1px solid {border}; border-radius: 14px; }}
    QFrame#hero QWidget {{ background: transparent; }}
    QLabel#heroTitle {{ font-size: 25px; font-weight: 700; }}
    QFrame#sidebar {{ background: {surface}; border: 1px solid {border}; border-radius: 12px; }}
    QFrame#sidebar QListWidget {{ border: none; background: transparent; }}
    QFrame#sidebar QListWidget::item {{ padding: 6px 10px; }}
    QLabel#dashboardValue {{ font-size: 19px; font-weight: 600; }}
    QPushButton#shortcut {{ background: {surface}; color: {fg}; border: 1px solid {border}; text-align: left; padding: 12px; }}
    QPushButton#shortcut:hover {{ border-color: #18a98c; }}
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
    QLineEdit, QPlainTextEdit, QTextBrowser, QTableWidget, QDateEdit, QTimeEdit, QSpinBox {{
        background: {surface}; border: 1px solid {border}; border-radius: 6px; padding: 6px;
        selection-background-color: #167c6a; selection-color: white;
    }}
    QTabWidget::pane {{ background: {bg}; border: 1px solid {border}; border-radius: 8px; top: -1px; }}
    QTabBar::tab {{ background: {surface}; color: {muted}; border: 1px solid {border}; padding: 10px 14px; margin-right: 3px; border-top-left-radius: 6px; border-top-right-radius: 6px; }}
    QTabBar::tab:selected {{ color: {fg}; border-bottom: 3px solid #18a98c; }}
    QHeaderView::section {{ background: {surface}; color: {muted}; padding: 7px; border: 0; border-bottom: 1px solid {border}; }}
    QProgressBar {{ background: {surface}; border: 1px solid {border}; border-radius: 7px; text-align: center; min-height: 18px; }}
    QProgressBar::chunk {{ background: #167c6a; border-radius: 6px; }}
    QScrollBar:vertical {{ background: {bg}; width: 10px; margin: 0; }}
    QScrollBar::handle:vertical {{ background: {border}; border-radius: 5px; min-height: 25px; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
    QCheckBox::indicator {{ width: 15px; height: 15px; border: 1px solid {muted}; border-radius: 4px; background: {surface}; }}
    QCheckBox::indicator:checked {{ background: #18a98c; border-color: #18a98c; }}
    QCheckBox::indicator:disabled {{ border-color: {border}; }}
    """

def label(text, role=None):
    result = QLabel(text)
    if role:
        result.setObjectName(role)
    result.setWordWrap(True)
    result.setTextFormat(Qt.TextFormat.PlainText)
    return result

def panel(title, value, detail):
    frame = QFrame()
    frame.setObjectName("panel")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 18, 18, 18)
    layout.addWidget(label(title, "muted"))
    frame.value_label = label(value, "value")
    frame.detail_label = label(detail, "muted")
    layout.addWidget(frame.value_label)
    layout.addWidget(frame.detail_label)
    return frame

class AdaptiveTabs(QTabWidget):
    """Size the visible tab, not the largest hidden tab."""
    def __init__(self):
        super().__init__()
        self.currentChanged.connect(lambda *_:self.updateGeometry())

    def _hint(self,minimum=False):
        widget=self.currentWidget()
        if widget is None:
            return super().minimumSizeHint() if minimum else super().sizeHint()
        size=widget.minimumSizeHint() if minimum else widget.sizeHint()
        header=self.tabBar().minimumSizeHint() if minimum else self.tabBar().sizeHint()
        return QSize(max(size.width()+12,header.width()+8),size.height()+header.height()+12)

    def sizeHint(self):
        return self._hint()

    def minimumSizeHint(self):
        return self._hint(True)

class MainWindow(QMainWindow):
    def __init__(self, runtime):
        super().__init__()
        self.font_family = apply_application_font()
        self.runtime = runtime
        self._locked = False
        self._lock_dialog = None
        self.notifications=NotificationCenter()
        self.setWindowTitle("ARGUS Assistant")
        self.icon=QIcon(str(Path(__file__).parent/"assets"/"argus-icon.png"))
        self.setWindowIcon(self.icon)
        self.resize(1180, 760)
        self.setMinimumSize(760, 500)
        root = QWidget()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(18, 18, 18, 18)
        outer.setSpacing(22)
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(214)
        nav_layout = QVBoxLayout(sidebar)
        nav_layout.setContentsMargins(10, 12, 10, 12)
        brand_row=QHBoxLayout()
        brand_icon=QLabel()
        brand_icon.setPixmap(self.icon.pixmap(35,35))
        brand_row.addWidget(brand_icon)
        brand_labels=QVBoxLayout()
        brand_labels.setSpacing(0)
        brand_labels.addWidget(label("ARGUS", "brand"))
        brand_labels.addWidget(label("ASSISTANT", "muted"))
        brand_row.addLayout(brand_labels,1)
        nav_layout.addLayout(brand_row)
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
        self.travel_previews={}
        self.news_previews={}
        self.world_news_previews={}
        self.graph_previews={}
        self.graph_pages=[]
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
                body.setSpacing(10)
                hero=QFrame()
                hero.setObjectName("hero")
                hero_row=QHBoxLayout(hero)
                hero_row.setContentsMargins(16,9,16,9)
                greeting=QVBoxLayout()
                greeting.setSpacing(4)
                self.greeting=label("Your workspace","heroTitle")
                self.clock=label("","muted")
                greeting.addWidget(self.greeting)
                greeting.addWidget(self.clock)
                greeting.addWidget(label("Local intelligence · your data stays in your control","muted"))
                hero_row.addLayout(greeting,1)
                hero_row.addWidget(Horizon())
                body.addWidget(hero)
                cards = QGridLayout()
                cards.setSpacing(9)
                self.dashboard_grid=cards
                for index,(key,title,value,detail) in enumerate([
                    ("workspace","Application","Local workspace","Data stored on this device."),
                    ("ai","AI provider","Local Ollama","Find an installed local model in AI Chat."),
                    ("connections","External providers","Disabled","Requests require opt-in in Settings."),
                    ("system","System status","Sampling","Live CPU and memory utilisation."),
                ]):
                    card=panel(title,value,detail)
                    card.layout().setContentsMargins(13,10,13,10)
                    card.layout().setSpacing(5)
                    card.layout().setAlignment(Qt.AlignmentFlag.AlignTop)
                    card.value_label.setObjectName("dashboardValue")
                    self.dashboard_cards[key]=card
                    if key=="system":
                        self.telemetry=TelemetryStrip()
                        self.telemetry.setMinimumHeight(42)
                        self.telemetry.setMaximumHeight(42)
                        card.layout().addWidget(self.telemetry)
                        card.layout().addWidget(label("CPU / teal · RAM / violet · recent samples","muted"))
                    cards.addWidget(card,index//2,index%2)
                    card.setVisible(runtime.config.dashboard_card(key))
                cards.setColumnStretch(0,1)
                cards.setColumnStretch(1,1)
                body.addLayout(cards)
                self.today_panel=TodayPanel(runtime,self.load_today_snapshot)
                body.addWidget(self.today_panel)
                body.addWidget(label("Quick access","muted"))
                shortcuts=QGridLayout()
                shortcuts.setSpacing(10)
                for i,name in enumerate(("AI Chat","Daily Briefing","Tasks","Finance","Global Intelligence","System")):
                    button=QPushButton(name)
                    button.setObjectName("shortcut")
                    button.clicked.connect(lambda checked=False,name=name:self.open_section(name))
                    shortcuts.addWidget(button,i//3,i%3)
                body.addLayout(shortcuts)
                notification_button=QPushButton("Session notifications")
                notification_button.clicked.connect(self.show_notifications)
                body.addWidget(notification_button)
                self.dashboard_sampler=Sampler()
            elif section == "AI Chat":
                self.chat_page = ChatPage(runtime)
                self.cloud_page = CloudPage(runtime)
                ai_tabs = AdaptiveTabs()
                ai_tabs.addTab(self.chat_page, "Local Ollama")
                ai_tabs.addTab(self.cloud_page, "Optional cloud")
                ai_tabs.addTab(ArchivePage(runtime,self.chat_page,lambda:ai_tabs.setCurrentIndex(0)), "Local archives")
                self.ai_tabs = ai_tabs
                body.addWidget(ai_tabs, 1)
            elif section == "Voice Assistant":
                self.voice_page = VoicePage(runtime, self.use_voice_text, self.ask_local_voice, self.latest_local_answer, self.review_voice_utility)
                body.addWidget(self.voice_page, 1)
            elif section == "Automations":
                self.automation_page = AutomationPage(runtime)
                body.addWidget(self.automation_page, 1)
            elif section == "Skills Marketplace":
                body.addWidget(SkillPage(runtime, self.automation_page.refresh), 1)
            elif section == "Agents":
                self.agents_page = AgentsPage(runtime,context_callback=self.use_saved_context)
                body.addWidget(self.agents_page, 1)
            elif section == "Integrations":
                body.addWidget(IntegrationsPage(runtime, self.use_saved_context), 1)
            elif section == "Global Intelligence":
                self.intelligence_page=IntelligencePage(runtime,self.notify,self.world_news_previews)
                body.addWidget(self.intelligence_page, 1)
            elif section == "Investments":
                invest_tabs = AdaptiveTabs()
                invest_page = InvestmentsPage(runtime,context_callback=self.use_saved_context)
                invest_tabs.addTab(invest_page, "Portfolio and projections")
                invest_tabs.addTab(PortfolioTrackingPage(invest_page.service,runtime), "Watchlist and history")
                self.portfolio_risk_page=PortfolioRiskPage(invest_page.service,runtime)
                invest_tabs.addTab(self.portfolio_risk_page, "Concentration and scenarios")
                body.addWidget(invest_tabs, 1)
            elif section == "Finance":
                finance_tabs = AdaptiveTabs()
                finance_page = FinancePage(runtime,context_callback=self.use_saved_context)
                finance_tabs.addTab(finance_page, "Accounts and transactions")
                finance_tabs.addTab(BudgetPage(finance_page.service), "Budgets and goals")
                finance_tabs.addTab(RecurringPage(finance_page.service), "Recurring estimates")
                finance_tabs.addTab(BillsPage(finance_page.service), "Confirmed bills")
                self.finance_insights_page=FinanceInsightsPage(finance_page.service,runtime,self.notify,lambda:not self._locked)
                finance_tabs.addTab(self.finance_insights_page, "Spending review")
                finance_tabs.addTab(CashFlowPage(finance_page.service), "Cash flow")
                finance_tabs.addTab(NetWorthPage(finance_page.service, lambda: Portfolio(runtime.config.root / "investments.db", Credentials())), "Net worth")
                body.addWidget(finance_tabs, 1)
            elif section == "Coding":
                coding_tabs=AdaptiveTabs()
                self.coding_page=CodingPage(runtime,self.use_voice_text)
                self.git_status_page=GitStatusPage(runtime)
                coding_tabs.addTab(self.coding_page,"Source review")
                coding_tabs.addTab(self.git_status_page,"Local Git status")
                body.addWidget(coding_tabs,1)
            elif section == "Research":
                research_tabs=AdaptiveTabs()
                local_research = ResearchPage(runtime, self.use_voice_text)
                self.research_page=local_research
                research_tabs.addTab(local_research,"Local documents")
                research_tabs.addTab(DocumentDiscoveryPage(runtime), "Discover documents")
                self.web_research_page=WebResearchPage(runtime)
                research_tabs.addTab(self.web_research_page,"Optional web research")
                research_tabs.addTab(BriefingHistoryPage(runtime, local_research.results.toPlainText, kind="research"), "Local evidence history")
                research_tabs.addTab(KnowledgePage(runtime), "Personal knowledge")
                body.addWidget(research_tabs,1)
            elif section == "Daily Briefing":
                briefing_tabs = AdaptiveTabs()
                briefing_page = BriefingPage(runtime, self.open_voice_text, graph_previews=self.graph_previews,news_previews=self.news_previews,travel_previews=self.travel_previews,read_callback=self.read_briefing_aloud,world_news_previews=self.world_news_previews)
                self.briefing_page=briefing_page
                briefing_tabs.addTab(briefing_page, "Daily briefing")
                briefing_tabs.addTab(BriefingHistoryPage(runtime, briefing_page.output.toPlainText), "Local history")
                self.weekly_review_page=WeeklyReviewPage(runtime)
                briefing_tabs.addTab(self.weekly_review_page, "Weekly review")
                briefing_tabs.addTab(NewsPage(runtime,self.news_previews),"Official news")
                briefing_tabs.addTab(TravelPage(runtime,self.travel_previews),"Travel")
                body.addWidget(briefing_tabs, 1)
            elif section == "Email drafts":
                email_tabs=AdaptiveTabs()
                email_tabs.addTab(EmailDraftPage(runtime, self.use_voice_text), "Drafts and local files")
                mail=GraphPage(runtime,"unread mail",self.graph_previews,self.use_voice_text)
                self.graph_pages.append(mail)
                email_tabs.addTab(mail,"Outlook unread mail")
                body.addWidget(email_tabs, 1)
            elif section == "Calendar":
                calendar_tabs = AdaptiveTabs()
                calendar_tabs.addTab(PlannerPage(runtime, "event",context_callback=self.use_saved_context), "Calendar")
                calendar_tabs.addTab(TimetablePage(runtime), "Weekly timetable")
                outlook=GraphPage(runtime,"calendar",self.graph_previews,self.use_voice_text)
                self.graph_pages.append(outlook)
                calendar_tabs.addTab(outlook,"Outlook read-only")
                body.addWidget(calendar_tabs, 1)
            elif section == "Tasks":
                planner_tabs = AdaptiveTabs()
                planner_tabs.addTab(PlannerPage(runtime, "task",context_callback=self.use_saved_context), "Tasks")
                planner_tabs.addTab(PlannerPage(runtime, "assignment",context_callback=self.use_saved_context), "Assignments")
                planner_tabs.addTab(PlannerPage(runtime, "note"), "Personal notes")
                planner_tabs.addTab(HabitsPage(runtime), "Habits")
                planner_tabs.addTab(GoalsPage(runtime,context_callback=self.use_saved_context), "Goals")
                self.reminders_page=RemindersPage(runtime, lambda: Planner(runtime.config.root / "planner.db", Credentials()), self.notify,context_callback=self.use_saved_context)
                planner_tabs.addTab(self.reminders_page, "Reminders")
                body.addWidget(planner_tabs, 1)
            elif section == "System":
                system_tabs = AdaptiveTabs()
                system_tabs.addTab(SystemPage(runtime), "Monitoring")
                self.computer_page=ComputerPage(runtime)
                self.system_tabs=system_tabs
                system_tabs.addTab(self.computer_page, "Computer utilities")
                system_tabs.addTab(ApplicationInventoryPage(runtime), "Installed apps")
                system_tabs.addTab(FileSearchPage(runtime), "File search")
                system_tabs.addTab(FileManagementPage(runtime), "File actions")
                body.addWidget(system_tabs, 1)
            elif section == "Memory":
                self.memory_page=MemoryPage(runtime,context_callback=self.use_saved_context)
                body.addWidget(self.memory_page,1)
            elif section == "Settings":
                body.addWidget(label("Appearance"))
                self.theme = QComboBox()
                self.theme.setAccessibleName("Colour theme")
                self.theme.addItems(["dark", "light"])
                self.theme.setCurrentText(runtime.config.theme())
                self.theme.currentTextChanged.connect(self.change_theme)
                body.addWidget(self.theme)
                body.addWidget(label("Dashboard cards"))
                for key, title in [("workspace", "Local workspace"), ("ai", "AI provider status"), ("connections", "Connected services"), ("system", "System status")]:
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
                body.addWidget(label("Off by default. New cloud AI, hosted OSIRIS, weather and public intelligence requests are blocked while disabled. Local services and already-started operations are unaffected."))
                body.addWidget(label("Saved-record local AI permissions"))
                self.memory_controls={}
                for scope,title in (("draft","Allow new saved-record context drafts"),("embeddings","Allow new memory embedding searches")):
                    control=QCheckBox(title)
                    control.setChecked(runtime.config.memory_permission(scope))
                    control.toggled.connect(lambda enabled,scope=scope:self.set_memory_permission(scope,enabled))
                    self.memory_controls[scope]=control
                    body.addWidget(control)
                body.addWidget(label("Individual approval still applies. Disabling a permission blocks new handoffs or memory searches; it does not erase existing drafts, conversation history or encrypted vectors. Manual viewing, editing, exporting and deleting remain available."))
                body.addWidget(label("Microphone and image privacy"))
                self.microphone_permission=QCheckBox("Allow new manually started microphone capture")
                self.microphone_permission.setChecked(runtime.config.microphone_allowed())
                self.microphone_permission.toggled.connect(self.set_microphone_permission)
                body.addWidget(self.microphone_permission)
                self.camera_permission=QCheckBox("Allow individually approved camera stills")
                self.camera_permission.setChecked(runtime.config.camera_allowed())
                self.camera_permission.toggled.connect(self.set_camera_permission)
                body.addWidget(self.camera_permission)
                self.sensor_status=label("Microphone: no ARGUS capture requested. Camera: off; explicit one-still capture available.")
                body.addWidget(self.sensor_status)
                inspect_sensors=QPushButton("Refresh ARGUS sensor activity")
                inspect_sensors.clicked.connect(self.refresh_sensor_status)
                body.addWidget(inspect_sensors)
                stop_sensors=QPushButton("Stop ARGUS microphone, speech and camera activity")
                stop_sensors.clicked.connect(self.stop_voice_activity)
                body.addWidget(stop_sensors)
                body.addWidget(label("Status describes ARGUS requests, not physical device state or other apps. Selected local images are processed only on individual approval. Local AI requires confirmation that Ollama cloud features are disabled."))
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
                inventory=QPushButton("Inspect or erase local saved records")
                inventory.clicked.connect(self.open_privacy_inventory)
                body.addWidget(inventory)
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
        self.notifications.add(message)
        if self._locked:
            return
        try:
            if self.runtime.config.notification_quiet():
                return
        except Exception:
            return  # Do not reveal notifications if the preference is unavailable.
        self.statusBar().showMessage(message, 15000)
        if self._tray is not None and QSystemTrayIcon.supportsMessages():
            self._tray.showMessage("ARGUS Assistant", message)

    def show_notifications(self):
        if self._locked:
            return
        dialog=QDialog(self)
        dialog.setWindowTitle("ARGUS · Session notifications")
        dialog.resize(600,350)
        layout=QVBoxLayout(dialog)
        layout.addWidget(label("Notifications are retained only until ARGUS closes. Quiet mode suppresses status and tray alerts, not in-app reminders or session history."))
        quiet=QCheckBox("Quiet mode")
        feedback=label("")
        try:
            quiet.setChecked(self.runtime.config.notification_quiet())
        except Exception:
            quiet.setEnabled(False)
            feedback.setText("Notification preference unavailable; alerts suppressed.")
        def set_quiet(enabled):
            try:
                self.runtime.config.set_notification_quiet(enabled)
                if enabled:self.statusBar().clearMessage()
                feedback.setText("Quiet mode saved." if enabled else "Alerts enabled.")
            except Exception:
                quiet.blockSignals(True)
                quiet.setChecked(not enabled)
                quiet.blockSignals(False)
                feedback.setText("Could not save notification preference.")
        quiet.toggled.connect(set_quiet)
        layout.addWidget(quiet)
        layout.addWidget(feedback)
        output=QPlainTextEdit()
        output.setReadOnly(True)
        def refresh():
            report="\n\n".join(f"{at} · {message}" for at,message in self.notifications.items()) or "No notifications this session."
            if report!=output.toPlainText():output.setPlainText(report)
        refresh()
        layout.addWidget(output,1)
        clear=QPushButton("Clear session notifications")
        clear.clicked.connect(lambda: (self.notifications.clear(),refresh()))
        layout.addWidget(clear)
        timer=QTimer(dialog)
        timer.timeout.connect(refresh)
        timer.start(1000)
        dialog.exec()
        timer.stop()
        dialog.deleteLater()

    def setup_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self._tray = QSystemTrayIcon(self.icon if not self.icon.isNull() else self.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon), self)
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

    def open_privacy_inventory(self):
        if self._locked:return
        from .privacy_inventory_ui import PrivacyInventoryDialog
        dialog=PrivacyInventoryDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def load_today_snapshot(self):
        from .today import today_snapshot
        from .timetable import Timetable
        from .habits import Habits
        root=self.runtime.config.root
        vault=Credentials()
        return today_snapshot(Planner(root/"planner.db",vault),Timetable(root/"timetable.db",vault),Habits(root/"habits.db",vault))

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
        self.today_panel.clear()
        self.intelligence_page.set_workspace_locked(True)
        self.portfolio_risk_page.set_workspace_locked(True)
        self.agents_page.set_workspace_locked(True)
        for research_page in (self.research_page,self.web_research_page,self.coding_page,self.git_status_page,self.memory_page):research_page.set_workspace_locked(True)
        for scheduled_page in (self.briefing_page,self.weekly_review_page,self.reminders_page,self.automation_page):scheduled_page.set_workspace_locked(True)
        for page in self.graph_pages:page.clear()
        if hasattr(self,"finance_insights_page"):self.finance_insights_page.pause_alerts()
        self.statusBar().clearMessage()
        if self.voice_page is not None:
            self.voice_page.set_workspace_locked(True)
        if self._quick is not None:
            self._quick.hide()
        self.centralWidget().hide()
        self._lock_dialog=LockDialog(self)
        self._lock_dialog.accepted.connect(self.unlock_workspace)
        self._lock_dialog.open()

    def unlock_workspace(self):
        self._locked=False
        self.intelligence_page.set_workspace_locked(False)
        self.portfolio_risk_page.set_workspace_locked(False)
        self.agents_page.set_workspace_locked(False)
        for research_page in (self.research_page,self.web_research_page,self.coding_page,self.git_status_page,self.memory_page):research_page.set_workspace_locked(False)
        for scheduled_page in (self.briefing_page,self.weekly_review_page,self.reminders_page,self.automation_page):scheduled_page.set_workspace_locked(False)
        if self.voice_page is not None:
            self.voice_page.set_workspace_locked(False)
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

    def open_voice_text(self,text):
        page=self.voice_page
        if self._locked or page is None or page.future is not None:return False
        existing=page.text.toPlainText()
        if existing.strip() and existing!=text:
            self.statusBar().showMessage("Voice draft retained. Clear it before loading a briefing.",10000)
            return False
        page.text.setPlainText(text)
        self.open_section("Voice Assistant")
        return True

    def read_briefing_aloud(self,text):
        page=self.voice_page
        if self._locked or page is None or page.future is not None or page.session_dialog is not None or getattr(page,"speaking",False):
            return "Voice output busy or workspace locked."
        if not isinstance(text,str) or not text.strip():return "No briefing available."
        if len(text)>10000:return "Briefing exceeds local speech limit. Open in voice assistant to select a shorter excerpt."
        if page.speaker is None:page.enable_speech()
        if page.speaker is None or not getattr(page,"voice_list",[]):
            return "Local Windows speech unavailable. Check installed SAPI voices."
        return page.speak_text(text)

    def review_voice_utility(self,name):
        if self._locked:return "Workspace locked; no command executed."
        page=self.computer_page
        if page.apps.findText(name)<0:return "Unsupported utility."
        page.apps.setCurrentText(name)
        self.system_tabs.setCurrentIndex(1)
        self.open_section("System")
        return "Command prepared in Computer utilities. Review and click Open selected Windows utility to approve."

    def ask_local_voice(self,text):
        if self._locked or self.chat_page is None:
            return "Local AI unavailable while the workspace is locked."
        chat=self.chat_page
        if chat.busy:
            return "Wait for the current local AI response to finish."
        existing=chat.prompt.toPlainText().strip()
        if existing and existing!=text:
            return "An existing local AI draft is retained. Review it in AI Chat first."
        if len(text)>8000:
            return "Question exceeds the 8,000 character local chat limit."
        self.ai_tabs.setCurrentIndex(0)
        self.open_section("AI Chat")
        if not chat.consent.isChecked() or not chat.models.currentText():
            return "Choose a model and confirm Ollama is local in AI Chat before asking."
        if len(chat.history)>=200:
            return "Start a new local conversation before asking."
        chat.prompt.setPlainText(text)
        chat.submit()
        return "Question submitted to the selected local AI model." if chat.busy else chat.status.text()

    def latest_local_answer(self):
        chat=self.chat_page
        if self._locked or chat is None or chat.busy or not chat.history:
            return None
        latest=chat.history[-1]
        return latest["content"] if latest["role"]=="assistant" else None

    def set_microphone_permission(self,enabled):
        try:self.runtime.config.set_microphone_allowed(enabled)
        except Exception:
            self.microphone_permission.blockSignals(True)
            self.microphone_permission.setChecked(False)
            self.microphone_permission.setEnabled(False)
            self.microphone_permission.blockSignals(False)
            self.statusBar().showMessage("Microphone preference unavailable.",10000)
            if self.voice_page is not None:self.voice_page.revoke_microphone()
            return
        if self.voice_page is not None:
            if not enabled:self.voice_page.revoke_microphone()
            else:
                self.voice_page.microphone_blocked=False
                self.voice_page.buttons()
        self.refresh_sensor_status()

    def set_camera_permission(self,enabled):
        try:self.runtime.config.set_camera_allowed(enabled)
        except Exception:
            self.camera_permission.blockSignals(True)
            self.camera_permission.setChecked(False)
            self.camera_permission.setEnabled(False)
            self.camera_permission.blockSignals(False)
            enabled=False
            self.statusBar().showMessage("Camera preference unavailable. No new capture will be allowed.",10000)
        if self.voice_page is not None:
            self.voice_page.camera_blocked=not enabled
            if not enabled:self.voice_page.stop_camera()
        self.refresh_sensor_status()

    def refresh_sensor_status(self):
        page=self.voice_page
        if page is None:return
        active=page.future is not None or page.session_dialog is not None
        speech=getattr(page,"speaking",False)
        self.sensor_status.setText(("Voice operation active or pending" if active else "No ARGUS recognition operation pending")
                                   +(" · speech active" if speech else " · no main speech output")
                                   +(" · Camera: capture requested" if page.camera_active() else " · Camera: off."))

    def stop_voice_activity(self):
        if self.voice_page is not None:
            self.voice_page.stop_camera()
            if self.voice_page.session_dialog is not None:self.voice_page.session_dialog.reject()
            self.voice_page.discard_result=True
            self.voice_page.stop_recording()
            self.voice_page.stop_speech()
        self.refresh_sensor_status()

    def set_memory_permission(self,scope,enabled):
        try:
            self.runtime.config.set_memory_permission(scope,enabled)
        except Exception:
            box=self.memory_controls[scope]
            box.blockSignals(True)
            try:box.setChecked(self.runtime.config.memory_permission(scope))
            except Exception:
                box.setChecked(False)
                box.setEnabled(False)
            box.blockSignals(False)
            self.statusBar().showMessage("Memory permission change failed; previous setting remains. Check local settings.",15000)

    def use_saved_context(self,text):
        if self._locked:return False
        try:allowed=self.runtime.config.memory_permission("draft")
        except Exception:allowed=False
        if not allowed:
            self.statusBar().showMessage("New saved-record AI drafts are disabled or unavailable in Settings.",15000)
            return False
        return self.use_voice_text(text)

    def use_voice_text(self, text):
        # Shared passive handoff from voice, coding, research, memory and email.
        # Never overwrite a different unsent message or submit automatically.
        chat=self.chat_page
        if self._locked or chat is None:return False
        self.ai_tabs.setCurrentIndex(0)
        self.open_section("AI Chat")
        if chat.busy:
            chat.status.setText("Wait for the current local AI response; incoming draft was not copied.")
            return False
        if not isinstance(text,str) or len(text)>8000:
            chat.status.setText("Incoming draft exceeds local AI prompt limits; nothing was changed.")
            return False
        existing=chat.prompt.toPlainText()
        if existing.strip() and existing!=text:
            chat.status.setText("Existing unsent draft retained. Clear or send it before preparing another.")
            return False
        chat.prompt.setPlainText(text)
        chat.status.setText("Draft prepared for review. Nothing has been sent.")
        return True

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,"dashboard_grid") and len(self.dashboard_cards)==4:
            columns=4 if self.width()>=1180 else 2
            if getattr(self,"_dashboard_columns",2)!=columns:
                self._dashboard_columns=columns
                for index,card in enumerate(self.dashboard_cards.values()):
                    self.dashboard_grid.removeWidget(card)
                    self.dashboard_grid.addWidget(card,index//columns,index%columns)
                for index in range(4):self.dashboard_grid.setColumnStretch(index,1 if index<columns else 0)
        chat=getattr(self,"chat_page",None)
        if chat is not None:
            chat.transcript.setMaximumHeight(max(100,self.height()-(510 if self.height()<700 else 420)))
            chat.prompt.setMaximumHeight(75 if self.height()<700 else 90)

    def closeEvent(self, event):
        if self._lock_dialog is not None:
            self._lock_dialog.done(QDialog.DialogCode.Rejected)
        self.cloud_page.cancel.set()
        self.agents_page.cancel.set()
        self.automation_page.cancel.set()
        if self.voice_page is not None:
            if self.voice_page.session_dialog is not None:self.voice_page.session_dialog.reject()
            self.voice_page.stop_camera()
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
        now=QDateTime.currentDateTime()
        self.clock.setText(now.toString("dddd, d MMMM yyyy  ·  HH:mm:ss"))
        hour=now.time().hour()
        self.greeting.setText("Good morning" if hour<12 else "Good afternoon" if hour<18 else "Good evening")
        current_day=now.date().toString("yyyy-MM-dd")
        if getattr(self,"_dashboard_day",current_day)!=current_day:self.today_panel.clear()
        self._dashboard_day=current_day
        if self.nav.currentRow()!=0:
            return
        if self.chat_page is not None:
            count=self.chat_page.models.count()
            self.dashboard_cards["ai"].detail_label.setText(f"{count} discovered local model(s)." if count else "Find installed local models in AI Chat.")
        self.dashboard_cards["connections"].value_label.setText("Opted in" if self.runtime.config.external_allowed() else "Disabled")
        self.dashboard_cards["connections"].detail_label.setText("External requests remain individually controlled." if self.runtime.config.external_allowed() else "Optional provider requests are blocked by default.")
        try:
            sample=self.dashboard_sampler.sample()
            self.telemetry.add_sample(sample.cpu_percent,sample.memory_percent)
            self.dashboard_cards["system"].value_label.setText(f"CPU {sample.cpu_percent:.0f}% · RAM {sample.memory_percent:.0f}%")
            self.dashboard_cards["system"].detail_label.setText(f"Storage {sample.disk_percent:.0f}% used · live local sample")
        except Exception:
            self.dashboard_cards["system"].value_label.setText("Unavailable")
            self.dashboard_cards["system"].detail_label.setText("No current local sample.")
            self.telemetry.clear_samples()

    def change_theme(self, theme):
        self.runtime.config.set_theme(theme)
        self.setStyleSheet(stylesheet(theme,self.font_family))
        self.statusBar().showMessage("Theme saved", 3000)
