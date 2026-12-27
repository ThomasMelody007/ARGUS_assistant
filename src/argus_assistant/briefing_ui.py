from datetime import datetime, timezone, timedelta
from PySide6.QtCore import QTimer, QTime
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QPlainTextEdit, QCheckBox, QTimeEdit, QLineEdit, QHBoxLayout, QMessageBox
from .briefing import build_briefing, should_run
from .planner import Planner
from .security import Credentials
from .storage import get_setting, set_setting
from .weather import WeatherClient, coordinates
from .finance import Ledger
from .investments import Portfolio
from .timetable import Timetable
from .osiris import ObservationStore
from .economic_data import EconomicStore
from .forecast_history import ForecastHistory
from .integrations import SnapshotArchive

class BriefingPage(QWidget):
    def __init__(self, runtime, speak_callback, graph_previews=None,news_previews=None,travel_previews=None,read_callback=None,world_news_previews=None):
        super().__init__()
        self.runtime = runtime
        self.travel_previews=travel_previews if travel_previews is not None else {}
        self.news_previews=news_previews if news_previews is not None else {}
        self.world_news_previews=world_news_previews if world_news_previews is not None else {}
        self.graph_previews=graph_previews if graph_previews is not None else {}
        self.speak_callback = speak_callback
        self.read_callback=read_callback
        self.workspace_locked=False
        self.discard=False
        self.future = None
        self.weather_future = None
        self.weather = None
        self.scheduled = False
        self.path = runtime.config.database
        layout = QVBoxLayout(self)
        self.info = QLabel("Generate a briefing from your local planner and system. External services are not connected yet.")
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        weather_controls = QHBoxLayout()
        self.latitude = QLineEdit()
        self.latitude.setPlaceholderText("Approx. latitude")
        self.longitude = QLineEdit()
        self.longitude.setPlaceholderText("Approx. longitude")
        self.weather_button = QPushButton("Fetch weather")
        self.weather_button.clicked.connect(self.fetch_weather)
        for widget in (self.latitude, self.longitude, self.weather_button):
            weather_controls.addWidget(widget)
        layout.addLayout(weather_controls)
        self.weather_status = QLabel("Optional: manually approve an approximate-location weather lookup. No location is fetched automatically.")
        self.weather_status.setWordWrap(True)
        layout.addWidget(self.weather_status)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output, 1)
        self.sections = {}
        row=QHBoxLayout()
        for key, title in (("planner","Planner"),("timetable","Timetable"),("system","System"),("weather","Weather")):
            box=QCheckBox(title)
            box.setChecked(get_setting(self.path,"briefing_section_"+key,"true")=="true")
            box.toggled.connect(lambda checked,key=key:set_setting(self.path,"briefing_section_"+key,"true" if checked else "false"))
            self.sections[key]=box
            row.addWidget(box)
        layout.addLayout(row)
        intel=QCheckBox("Include last stored global intelligence counts (no live requests)")
        intel.setChecked(get_setting(self.path,"briefing_section_intelligence","false")=="true")
        intel.toggled.connect(lambda checked:set_setting(self.path,"briefing_section_intelligence","true" if checked else "false"))
        self.sections["intelligence"]=intel
        layout.addWidget(intel)
        economics=QCheckBox("Include stored official UK economic releases (no live requests)")
        economics.setChecked(get_setting(self.path,"briefing_section_economics","false")=="true")
        economics.toggled.connect(lambda checked:set_setting(self.path,"briefing_section_economics","true" if checked else "false"))
        self.sections["economics"]=economics
        layout.addWidget(economics)
        news=QCheckBox("Include cached GOV.UK headlines for my selected topic (no live requests)")
        news.setChecked(get_setting(self.path,"briefing_section_news","false")=="true")
        news.toggled.connect(lambda checked:set_setting(self.path,"briefing_section_news","true" if checked else "false"))
        self.sections["news"]=news
        layout.addWidget(news)
        world_news=QCheckBox("Include cached international news for my selected topic (no live requests)")
        world_news.setChecked(get_setting(self.path,"briefing_section_world_news","false")=="true")
        world_news.toggled.connect(lambda checked:set_setting(self.path,"briefing_section_world_news","true" if checked else "false"))
        self.sections["world_news"]=world_news
        layout.addWidget(world_news)
        travel=QCheckBox("Include recently collected London transport status (no live requests)")
        travel.setChecked(get_setting(self.path,"briefing_section_travel","false")=="true")
        travel.toggled.connect(lambda checked:set_setting(self.path,"briefing_section_travel","true" if checked else "false"))
        self.sections["travel"]=travel
        layout.addWidget(travel)
        self.compact=QCheckBox("Compact briefing (up to three entries per list)")
        self.compact.setChecked(get_setting(self.path,"briefing_compact","false")=="true")
        self.compact.toggled.connect(lambda checked:set_setting(self.path,"briefing_compact","true" if checked else "false"))
        layout.addWidget(self.compact)
        self.include_finance = QCheckBox("Include my manual finance and investment summaries for this run only")
        layout.addWidget(self.include_finance)
        self.include_benchmark=QCheckBox("Include my latest saved historical benchmark for this run only")
        layout.addWidget(self.include_benchmark)
        self.include_partners=QCheckBox("Include saved ARGUS partner metrics for this run only")
        layout.addWidget(self.include_partners)
        self.include_graph=QCheckBox("Include recent Outlook session previews for this run only")
        layout.addWidget(self.include_graph)
        self.generate = QPushButton("Generate briefing")
        self.generate.clicked.connect(self.start)
        layout.addWidget(self.generate)
        self.speak = QPushButton("Open in voice assistant")
        self.speak.clicked.connect(lambda: self.speak_callback(self.output.toPlainText()))
        self.speak.setEnabled(False)
        layout.addWidget(self.speak)
        if read_callback is not None:
            self.read=QPushButton("Read this briefing aloud locally")
            self.read.clicked.connect(self.read_current)
            self.read.setEnabled(False)
            layout.addWidget(self.read)
        self.schedule = QCheckBox("Generate daily while ARGUS is running")
        self.schedule.setChecked(get_setting(self.path, "briefing_enabled", "false") == "true")
        layout.addWidget(self.schedule)
        self.time = QTimeEdit()
        self.time.setDisplayFormat("HH:mm")
        saved = QTime.fromString(get_setting(self.path, "briefing_time", "07:30"), "HH:mm")
        self.time.setTime(saved if saved.isValid() else QTime(7,30))
        layout.addWidget(self.time)
        self.schedule.toggled.connect(self.save_preferences)
        self.time.timeChanged.connect(self.save_preferences)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(1000)

    def set_workspace_locked(self,locked):
        self.workspace_locked=locked
        if locked:
            self.discard=True
            self.output.clear()
            self.speak.setEnabled(False)
            if hasattr(self,"read"):self.read.setEnabled(False)
            if self.future is not None:self.future.cancel()
            self.info.setText("Briefing paused for privacy lock.")
        self.generate.setEnabled(not locked and self.future is None)

    def read_current(self):
        if self.workspace_locked or not self.read_callback or not self.output.toPlainText().strip():return
        if QMessageBox.question(self,"Approve audible briefing","Speak this briefing aloud using the local Windows voice? Personal information could be heard by people nearby. Nothing is sent to a model.",
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        self.info.setText(self.read_callback(self.output.toPlainText()))

    def fetch_weather(self):
        if self.workspace_locked or self.weather_future is not None:
            return
        if not self.runtime.config.external_allowed():
            self.weather_status.setText("External connections are disabled in Settings.")
            return
        try:
            lat,lon=coordinates(self.latitude.text(),self.longitude.text())
        except (ValueError,TypeError):
            self.weather_status.setText("Enter valid approximate coordinates.")
            return
        if QMessageBox.question(self,"Approve weather lookup",f"Send approximate coordinates {lat}, {lon} to Open-Meteo?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            if not self.runtime.config.external_allowed():return
            self.weather_button.setEnabled(False)
            self.weather_status.setText("Fetching weather…")
            self.weather_future=self.runtime.tasks.submit(WeatherClient().fetch,lat,lon,True)

    def save_preferences(self, *_):
        set_setting(self.path, "briefing_enabled", "true" if self.schedule.isChecked() else "false")
        set_setting(self.path, "briefing_time", self.time.time().toString("HH:mm"))

    def start(self, checked=False, scheduled=False):
        if self.workspace_locked or self.future is not None:
            return
        self.discard=False
        self.scheduled = scheduled
        include_finance = not scheduled and self.include_finance.isChecked()
        if include_finance:
            self.include_finance.setChecked(False)
            include_finance = QMessageBox.question(self,"Approve personal financial summary","Include local financial and investment records in this briefing only?") == QMessageBox.StandardButton.Yes
        include_benchmark=not scheduled and self.include_benchmark.isChecked()
        if include_benchmark:
            self.include_benchmark.setChecked(False)
            include_benchmark=QMessageBox.question(self,"Approve historical research summary","Include the latest encrypted historical benchmark metrics and dataset fingerprint in this briefing only?")==QMessageBox.StandardButton.Yes
        include_partners=not scheduled and self.include_partners.isChecked()
        if include_partners:
            self.include_partners.setChecked(False)
            include_partners=QMessageBox.question(self,"Approve ARGUS partner summary","Include saved imported partner aggregate metrics in this briefing only?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes
        graph=()
        if not scheduled and self.include_graph.isChecked():
            self.include_graph.setChecked(False)
            if QMessageBox.question(self,"Approve Outlook briefing","Include previously fetched mail subjects, sender names and calendar metadata in this local briefing only?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
                graph=tuple(self.graph_previews.values())
        self.generate.setEnabled(False)
        self.speak.setEnabled(False)
        if hasattr(self,"read"):self.read.setEnabled(False)
        self.info.setText("Collecting local information…")
        sections={key for key,box in self.sections.items() if box.isChecked()} | {"unavailable"}
        if include_benchmark:sections.add("benchmark")
        if include_partners:sections.add("partners")
        if graph:sections.add("graph")
        compact=self.compact.isChecked()
        weather=self.weather if "weather" in sections else None
        world_news=self.world_news_previews.get(get_setting(self.path,"world_news_topic","Economy and markets")) if "world_news" in sections else None
        news=self.news_previews.get(get_setting(self.path,"news_topic","All government announcements")) if "news" in sections else None
        travel=tuple(self.travel_previews.values()) if "travel" in sections else ()
        def work():
            try:
                planner = Planner(self.runtime.config.root / "planner.db", Credentials()) if "planner" in sections else None
            except Exception:
                planner = None
            try:
                timetable=Timetable(self.runtime.config.root/"timetable.db",Credentials()) if "timetable" in sections else None
            except Exception:
                timetable=None
            ledger=portfolio=None
            if include_finance:
                try:
                    ledger=Ledger(self.runtime.config.root/"finance.db",Credentials())
                    portfolio=Portfolio(self.runtime.config.root/"investments.db",Credentials())
                except Exception:
                    pass
            intelligence=ObservationStore(self.runtime.config.root/"osiris.db") if "intelligence" in sections else None
            economics=EconomicStore(self.runtime.config.root/"economics.db") if "economics" in sections else None
            benchmark=ForecastHistory(self.runtime.config.root/"forecast.db",Credentials()) if include_benchmark else None
            partners=SnapshotArchive(self.runtime.config.root/"integrations.db",Credentials()) if include_partners else None
            return build_briefing(planner,weather=weather,ledger=ledger,portfolio=portfolio,timetable=timetable,sections=sections,compact=compact,intelligence=intelligence,economics=economics,benchmark=benchmark,partners=partners,graph=graph,news=news,travel=travel,world_news=world_news)
        self.future = self.runtime.tasks.submit(work)

    def poll(self):
        if self.weather_future is not None and self.weather_future.done():
            try:
                self.weather=self.weather_future.result()
                self.weather_status.setText("Weather retrieved. Generate briefing to include this forecast for up to 30 minutes.")
            except Exception:
                self.weather=None
                self.weather_status.setText("Weather provider unavailable or returned invalid data.")
            self.weather_future=None
            self.weather_button.setEnabled(True)
        if self.future is not None and self.future.done():
            try:
                result=self.future.result()
                if not self.discard and not self.workspace_locked:
                    self.output.setPlainText(result)
                    self.speak.setEnabled(True)
                    if hasattr(self,"read"):self.read.setEnabled(True)
                if self.scheduled and not self.discard and not self.workspace_locked:
                    set_setting(self.path, "briefing_last_date", datetime.now().date().isoformat())
                self.info.setText("Briefing discarded for privacy lock." if self.discard else "Briefing ready · local data and any approved recent weather")
            except Exception:
                self.info.setText("Briefing generation failed.")
                if self.scheduled and not self.discard:
                    self.schedule.setChecked(False)
            self.future = None
            self.generate.setEnabled(not self.workspace_locked)
        if not self.workspace_locked and self.future is None and self.schedule.isChecked():
            now = datetime.now()
            time = self.time.time()
            if should_run(now, time.hour(), time.minute(), get_setting(self.path, "briefing_last_date", "")):
                self.start(scheduled=True)
