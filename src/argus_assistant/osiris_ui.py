import time
from PySide6.QtCore import QTimer, QUrl, Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, QAbstractItemView, QDialog, QComboBox, QSpinBox, QMessageBox
from .osiris import Osiris, ObservationStore
from .forecast_ui import ForecastPage
from .earthquakes import EarthquakeClient
from .cyber_catalog import CyberCatalogClient
from .disasters import DisasterClient

class IntelligencePage(QWidget):
    def __init__(self,runtime,notify=None):
        super().__init__()
        self.runtime = runtime
        self.notify=notify
        self.watch=None
        self.future = None
        self.last_request = None
        self.last_usgs = None
        self.last_cyber = None
        self.last_disaster = None
        layout = QVBoxLayout(self)
        self.status = QLabel("OSIRIS data is not connected. Refresh makes read-only requests to the selected host.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.origin = QLineEdit("https://www.osirisai.live")
        self.origin.setAccessibleName("OSIRIS origin")
        layout.addWidget(self.origin)
        self.refresh = QPushButton("Collect aggregate intelligence")
        self.refresh.clicked.connect(self.collect)
        layout.addWidget(self.refresh)
        self.usgs = QPushButton("Collect USGS earthquake counts (public feed)")
        self.usgs.clicked.connect(self.collect_usgs)
        layout.addWidget(self.usgs)
        self.cyber = QPushButton("Collect CISA defensive vulnerability counts")
        self.cyber.clicked.connect(self.collect_cyber)
        layout.addWidget(self.cyber)
        catalog=QPushButton("Search CISA defensive vulnerability catalogue")
        catalog.clicked.connect(self.open_cyber_catalog)
        layout.addWidget(catalog)
        self.disaster=QPushButton("Collect GDACS natural hazard counts")
        self.disaster.clicked.connect(self.collect_disaster)
        layout.addWidget(self.disaster)
        self.table = QTableWidget(0,4)
        self.table.setHorizontalHeaderLabels(["Metric","Count","Provider time (UTC)","Coverage / freshness"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table,1)
        self.detail = QLabel("Reported feed counts are not verified economic activity or market predictions.")
        self.detail.setWordWrap(True)
        layout.addWidget(self.detail)
        if notify is not None:
            self.watch_button=QPushButton("Configure session count-change alert")
            self.watch_button.clicked.connect(self.configure_watch)
            layout.addWidget(self.watch_button)
            self.watch_status=QLabel("No session count-change watch enabled.")
            self.watch_status.setWordWrap(True)
            self.watch_status.setTextFormat(Qt.TextFormat.PlainText)
            layout.addWidget(self.watch_status)
        link = QPushButton("Open OSIRIS interactive map in browser")
        link.clicked.connect(self.open_map)
        layout.addWidget(link)
        native = QPushButton("Open local seismic intelligence map")
        native.clicked.connect(self.open_earthquake_map)
        maps=QHBoxLayout()
        maps.addWidget(native)
        hazards=QPushButton("Open local multi-hazard intelligence map")
        hazards.clicked.connect(self.open_hazards_map)
        maps.addWidget(hazards)
        layout.addLayout(maps)
        unified=QPushButton("Open unified natural hazard map / globe")
        unified.clicked.connect(self.open_unified_map)
        layout.addWidget(unified)
        history=QPushButton("Open stored observation history")
        history.clicked.connect(self.open_history)
        tools=QHBoxLayout()
        tools.addWidget(history)
        economics=QPushButton("UK economic releases")
        economics.clicked.connect(self.open_economics)
        tools.addWidget(economics)
        warnings=QPushButton("UK weather warnings")
        warnings.clicked.connect(self.open_uk_warnings)
        layout.addLayout(tools)
        weather_tools=QHBoxLayout()
        weather_tools.addWidget(warnings)
        space=QPushButton("Space weather (NOAA)")
        space.clicked.connect(self.open_space_weather)
        weather_tools.addWidget(space)
        satellite=QPushButton("Earth imagery (NASA EPIC)")
        satellite.clicked.connect(self.open_satellite)
        weather_tools.addWidget(satellite)
        layout.addLayout(weather_tools)
        layout.addWidget(QLabel("Historical financial research"))
        layout.addWidget(ForecastPage(runtime), 1)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(500)

    def clear_watch(self):
        self.watch=None
        if hasattr(self,"watch_status"):
            self.watch_status.setText("No session count-change watch enabled.")
            self.watch_button.setText("Configure session count-change alert")

    def configure_watch(self):
        if self.watch is not None:
            self.clear_watch()
            return
        try:rows=ObservationStore(self.runtime.config.root/"osiris.db").latest(100)
        except Exception:rows=[]
        if not rows:
            self.watch_status.setText("Collect a source snapshot before configuring a watch.")
            return
        dialog=QDialog(self)
        dialog.setWindowTitle("ARGUS · Session source count-change watch")
        layout=QVBoxLayout(dialog)
        message=QLabel("Review one source's reported count each time you manually collect new snapshots. No background requests. Count changes may reflect feed coverage rather than real events.")
        message.setWordWrap(True)
        layout.addWidget(message)
        choice=QComboBox()
        for row in rows:choice.addItem(f"{row.metric} · {row.count} · {row.source}",row)
        layout.addWidget(choice)
        threshold=QSpinBox()
        threshold.setRange(1,1_000_000)
        threshold.setValue(10)
        threshold.setPrefix("Absolute change ≥ ")
        layout.addWidget(threshold)
        approve=QPushButton("Enable this session watch")
        approve.clicked.connect(dialog.accept)
        layout.addWidget(approve)
        if dialog.exec()!=QDialog.DialogCode.Accepted:
            dialog.deleteLater()
            return
        from .intelligence_watch import ObservationWatch
        self.watch=ObservationWatch(choice.currentData(),threshold.value())
        self.watch_status.setText(f"Watching {self.watch.baseline.metric} · {self.watch.baseline.source} · absolute change ≥ {self.watch.threshold}. No background data collection.")
        self.watch_button.setText("Stop session count-change alert")
        dialog.deleteLater()

    def open_cyber_catalog(self):
        from .cyber_catalog_ui import CyberCatalogDialog
        dialog=CyberCatalogDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def open_unified_map(self):
        from .unified_map_ui import UnifiedHazardDialog
        dialog=UnifiedHazardDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def open_hazards_map(self):
        from .disaster_map_ui import DisasterMapDialog
        dialog=DisasterMapDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def open_earthquake_map(self):
        from .earthquake_map_ui import EarthquakeMapDialog
        dialog = EarthquakeMapDialog(self.runtime, self)
        dialog.exec()
        dialog.deleteLater()

    def open_satellite(self):
        from .satellite_ui import SatelliteDialog
        dialog=SatelliteDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def open_space_weather(self):
        from .space_weather_ui import SpaceWeatherDialog
        dialog=SpaceWeatherDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def open_uk_warnings(self):
        from .uk_weather_warnings_ui import UKWarningsDialog
        dialog=UKWarningsDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def open_economics(self):
        from .economic_ui import EconomicDialog
        dialog=EconomicDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def open_history(self):
        from .intelligence_history_ui import IntelligenceHistoryPage
        dialog=QDialog(self)
        dialog.setWindowTitle("ARGUS · Stored intelligence observations")
        dialog.resize(850,500)
        layout=QVBoxLayout(dialog)
        page=IntelligenceHistoryPage(self.runtime)
        layout.addWidget(page)
        page.refresh()
        dialog.exec()
        dialog.deleteLater()

    def open_map(self):
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections are disabled in Settings.")
            return
        QDesktopServices.openUrl(QUrl("https://www.osirisai.live/"))

    def collect(self):
        if self.future is not None or (self.last_request is not None and time.monotonic()-self.last_request < 60):
            self.status.setText("Allow 60 seconds between collection requests.")
            return
        try:
            client = Osiris(self.origin.text().strip())
        except ValueError:
            self.status.setText("Use hosted OSIRIS HTTPS or loopback self-hosted HTTP.")
            return
        if client.secure and not self.runtime.config.external_allowed():
            self.status.setText("Hosted providers are disabled in Settings. Loopback OSIRIS remains available.")
            return
        self.last_request = time.monotonic()
        self.refresh.setEnabled(False)
        self.status.setText("Requesting documented public feeds…")
        def work():
            values,failures = [],[]
            for label, operation in [("Statistics",client.stats),("Commercial aviation",client.commercial),("Maritime",client.maritime)]:
                try:
                    values.extend(operation())
                except Exception:
                    failures.append(label)
            if values:
                ObservationStore(self.runtime.config.root/"osiris.db").append(values)
            return values,failures
        self.future = self.runtime.tasks.submit(work)

    def collect_usgs(self):
        self.collect_public(EarthquakeClient(), "USGS", "last_usgs")

    def collect_cyber(self):
        self.collect_public(CyberCatalogClient(), "CISA", "last_cyber")

    def collect_disaster(self):
        self.collect_public(DisasterClient(), "GDACS", "last_disaster")

    def collect_public(self, client, label, timestamp):
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections are disabled in Settings.")
            return
        last=getattr(self,timestamp)
        if self.future is not None or (last is not None and time.monotonic()-last<60):
            self.status.setText(f"Allow 60 seconds between {label} requests.")
            return
        setattr(self,timestamp,time.monotonic())
        self.usgs.setEnabled(False)
        self.cyber.setEnabled(False)
        self.disaster.setEnabled(False)
        self.refresh.setEnabled(False)
        self.status.setText(f"Requesting {label} public aggregate data…")
        def work():
            values = client.fetch(approved=True)
            ObservationStore(self.runtime.config.root/"osiris.db").append(values)
            return values,[]
        self.future=self.runtime.tasks.submit(work)

    def poll(self):
        if self.future is not None and self.future.done():
            try:
                values,failures = self.future.result()
                self.table.setRowCount(len(values))
                for index,row in enumerate(values):
                    for col,value in enumerate((row.metric,str(row.count),row.provider_at or "Unavailable",row.quality)):
                        item = QTableWidgetItem(value)
                        item.setToolTip(row.source)
                        self.table.setItem(index,col,item)
                self.status.setText(f"{len(values)} reported observations collected." + (" Unavailable: "+", ".join(failures) if failures else ""))
                if self.watch is not None:
                    message=self.watch.update(values)
                    if message and self.notify is not None:self.notify(message)
            except Exception:
                self.table.setRowCount(0)
                self.status.setText("Intelligence collection failed; no fabricated counts shown.")
            self.future = None
        self.refresh.setEnabled(self.future is None and (self.last_request is None or time.monotonic()-self.last_request>=60))
        self.usgs.setEnabled(self.future is None and (self.last_usgs is None or time.monotonic()-self.last_usgs>=60))
        self.cyber.setEnabled(self.future is None and (self.last_cyber is None or time.monotonic()-self.last_cyber>=60))
        self.disaster.setEnabled(self.future is None and (self.last_disaster is None or time.monotonic()-self.last_disaster>=60))
