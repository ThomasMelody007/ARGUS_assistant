import time
from PySide6.QtCore import QTimer, QUrl, Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, QAbstractItemView, QHeaderView, QDialog, QComboBox, QSpinBox, QMessageBox
from .osiris import Osiris, ObservationStore
from .earthquakes import EarthquakeClient
from .cyber_catalog import CyberCatalogClient
from .disasters import DisasterClient

class IntelligencePage(QWidget):
    def __init__(self,runtime,notify=None,world_news_previews=None):
        super().__init__()
        self.runtime = runtime
        self.notify=notify
        self.world_news_previews=world_news_previews if world_news_previews is not None else {}
        self.watch=None
        self.workspace_locked=False
        self.future = None
        self.last_request = None
        self.last_usgs = None
        self.last_cyber = None
        self.last_disaster = None
        layout = QVBoxLayout(self)
        self.status = QLabel("OSIRIS data is not connected. Refresh makes read-only requests to the selected host.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        map_actions=QHBoxLayout()
        unified=QPushButton("Open native map / globe")
        unified.clicked.connect(self.open_unified_map)
        map_actions.addWidget(unified,2)
        link=QPushButton("Open full OSIRIS map")
        link.clicked.connect(self.open_map)
        map_actions.addWidget(link,1)
        layout.addLayout(map_actions)
        self.origin=QLineEdit("https://www.osirisai.live")
        self.origin.setAccessibleName("OSIRIS origin")
        source=QHBoxLayout()
        source.addWidget(self.origin,2)
        self.refresh=QPushButton("Collect OSIRIS counts")
        self.refresh.clicked.connect(self.collect)
        source.addWidget(self.refresh,1)
        layout.addLayout(source)
        public=QHBoxLayout()
        self.usgs=QPushButton("USGS seismic counts")
        self.usgs.clicked.connect(self.collect_usgs)
        public.addWidget(self.usgs)
        self.cyber=QPushButton("CISA vulnerability counts")
        self.cyber.clicked.connect(self.collect_cyber)
        public.addWidget(self.cyber)
        self.disaster=QPushButton("GDACS hazard counts")
        self.disaster.clicked.connect(self.collect_disaster)
        public.addWidget(self.disaster)
        layout.addLayout(public)
        self.table=QTableWidget(0,4)
        self.table.setHorizontalHeaderLabels(["Metric","Count","Provider time (UTC)","Coverage / freshness"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setMinimumHeight(174)
        header=self.table.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1,QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(1,78)
        layout.addWidget(self.table,1)
        self.detail=QLabel("Reported feed counts are not verified economic activity or market predictions.")
        self.detail.setWordWrap(True)
        layout.addWidget(self.detail)
        if notify is not None:
            watch_row=QHBoxLayout()
            self.watch_button=QPushButton("Configure session count-change alert")
            self.watch_button.clicked.connect(self.configure_watch)
            watch_row.addWidget(self.watch_button)
            self.watch_status=QLabel("No session count-change watch enabled.")
            self.watch_status.setWordWrap(True)
            self.watch_status.setTextFormat(Qt.TextFormat.PlainText)
            watch_row.addWidget(self.watch_status,1)
            layout.addLayout(watch_row)
        for choices in (
            (("Seismic map",self.open_earthquake_map),("GDACS hazard map",self.open_hazards_map),("CISA defensive catalogue",self.open_cyber_catalog)),
            (("Observation history",self.open_history),("UK economic releases",self.open_economics),("UK weather warnings",self.open_uk_warnings)),
            (("NOAA space weather",self.open_space_weather),("NASA Earth imagery",self.open_satellite),("Historical financial research",self.open_forecast)),
        ):
            row=QHBoxLayout()
            for label,callback in choices:
                button=QPushButton(label)
                button.clicked.connect(callback)
                row.addWidget(button,1)
            layout.addLayout(row)
        news=QPushButton("International news coverage")
        news.clicked.connect(self.open_world_news)
        row=QHBoxLayout()
        row.addWidget(news,1)
        commodities=QPushButton("World Bank commodity prices")
        commodities.clicked.connect(self.open_commodities)
        row.addWidget(commodities,1)
        trade=QPushButton("Supply-chain indicators")
        trade.clicked.connect(self.open_trade_history)
        row.addWidget(trade,1)
        layout.addLayout(row)
        self.forecast_dialog=None
        self.world_news_dialog=None
        self.trade_dialog=self.commodity_dialog=None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(500)

    def set_workspace_locked(self,locked):
        self.workspace_locked=locked
        if locked:
            self.clear_watch()
            if self.world_news_dialog is not None:self.world_news_dialog.reject()
            for dialog in (self.trade_dialog,self.commodity_dialog):
                if dialog is not None:dialog.reject()
        if self.forecast_dialog is not None:
            self.forecast_page.set_workspace_locked(locked)
            if locked:self.forecast_dialog.reject()

    def open_commodities(self):
        if self.workspace_locked:return
        from .commodities_ui import CommodityDialog
        dialog=CommodityDialog(self.runtime,self)
        self.commodity_dialog=dialog
        try:dialog.exec()
        finally:
            self.commodity_dialog=None
            dialog.deleteLater()

    def open_trade_history(self):
        if self.workspace_locked:return
        from .trade_history_ui import TradeHistoryDialog
        dialog=TradeHistoryDialog(self.runtime,self)
        self.trade_dialog=dialog
        try:dialog.exec()
        finally:
            self.trade_dialog=None
            dialog.deleteLater()

    def open_world_news(self):
        if self.workspace_locked:return
        from .international_news_ui import InternationalNewsDialog
        dialog=InternationalNewsDialog(self.runtime,self.world_news_previews,self)
        self.world_news_dialog=dialog
        try:dialog.exec()
        finally:
            self.world_news_dialog=None
            dialog.deleteLater()

    def open_forecast(self):
        if self.workspace_locked:return
        from .forecast_ui import ForecastPage
        if self.forecast_dialog is None:
            self.forecast_dialog=QDialog(self)
            self.forecast_dialog.setWindowTitle("ARGUS · Historical financial research")
            self.forecast_dialog.resize(960,640)
            layout=QVBoxLayout(self.forecast_dialog)
            self.forecast_page=ForecastPage(self.runtime)
            layout.addWidget(self.forecast_page)
        self.forecast_dialog.exec()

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
