import time
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,QCheckBox,QPushButton,QListWidget,QMessageBox
from .disaster_map import KINDS
from .disasters import DisasterClient
from .earthquake_map_ui import MapCanvas


class DisasterMapDialog(QDialog):
    def __init__(self,runtime,parent=None,client=None):
        super().__init__(parent)
        self.runtime,self.client=runtime,client or DisasterClient()
        self.snapshot=self.future=self.last_request=None
        self.setWindowTitle("ARGUS · Global natural hazard map")
        self.resize(1100,640)
        layout=QVBoxLayout(self)
        self.status=QLabel("GDACS reported recent natural hazards, not a complete global inventory. No data requested yet.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        actions=QHBoxLayout()
        self.fetch=QPushButton("Retrieve GDACS reports")
        self.fetch.clicked.connect(self.collect)
        actions.addWidget(self.fetch)
        reset=QPushButton("Reset map view")
        actions.addWidget(reset)
        globe=QCheckBox("Globe view")
        actions.addWidget(globe)
        layout.addLayout(actions)
        layers=QGridLayout()
        self.layers={}
        for i,(code,name) in enumerate(KINDS.items()):
            check=QCheckBox(name)
            check.setChecked(True)
            check.toggled.connect(self.render)
            self.layers[code]=check
            layers.addWidget(check,i//3,i%3)
        layout.addLayout(layers)
        body=QHBoxLayout()
        self.canvas=MapCanvas()
        globe.toggled.connect(self.canvas.set_globe)
        self.canvas.setAccessibleName("Natural hazard map; use adjacent list to select events")
        reset.clicked.connect(self.canvas.reset_view)
        body.addWidget(self.canvas,3)
        self.rows=QListWidget()
        body.addWidget(self.rows,1)
        layout.addLayout(body,1)
        self.canvas.selected.connect(self.rows.setCurrentRow)
        self.rows.currentRowChanged.connect(self.select)
        self.detail=QLabel("Select a reported event. Marker colours show GDACS alert level.")
        self.detail.setTextFormat(Qt.TextFormat.PlainText)
        self.detail.setWordWrap(True)
        layout.addWidget(self.detail)
        layout.addWidget(QLabel("Map: Natural Earth · green / orange / red = GDACS published alert level · scroll to zoom, drag to pan/rotate"))
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        if self.last_request is not None and time.monotonic()-self.last_request<60:
            self.status.setText("Allow 60 seconds between GDACS requests.")
            return
        if QMessageBox.question(self,"Approve public GDACS request","Retrieve the public GDACS natural hazard feed? No personal data or location is sent.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        self.last_request=time.monotonic()
        self.snapshot=None
        self.render()
        self.status.setText("Retrieving GDACS reports…")
        self.fetch.setEnabled(False)
        self.future=self.runtime.tasks.submit(self.client.fetch_map,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:self.snapshot=self.future.result()
        except Exception:self.snapshot=None
        self.future=None
        self.timer.stop()
        self.fetch.setEnabled(True)
        self.render()
        if self.snapshot is None:self.status.setText("GDACS unavailable; no event positions inferred.")

    def render(self):
        snapshot=self.snapshot
        events=snapshot.events if snapshot else ()
        self.canvas.events=tuple(e for e in events if self.layers[e.kind].isChecked())
        self.rows.clear()
        for event in self.canvas.events:
            self.rows.addItem(f"{KINDS[event.kind]} · {event.alert} · {event.description}")
        for code,check in self.layers.items():
            check.setText(f"{KINDS[code]} ({sum(e.kind==code for e in events)})")
        self.select(-1)
        if snapshot:self.status.setText(f"{len(self.canvas.events)} layer-enabled / {snapshot.reported} reported supported events · {snapshot.omitted} missing valid point coordinates · {snapshot.quality}\nProvider: {snapshot.provider_at or 'unavailable'} · retrieved: {snapshot.retrieved_at}")

    def select(self,index):
        self.canvas.active=index
        self.canvas.update()
        if 0<=index<len(self.canvas.events):
            event=self.canvas.events[index]
            self.detail.setText(f"{KINDS[event.kind]} · GDACS {event.alert} alert · {event.description}\nReported point {event.latitude:.3f}°, {event.longitude:.3f}° · event {event.ident}")
        else:self.detail.setText("Select a reported event. Marker colours show GDACS alert level.")

    def done(self,result):
        self.timer.stop()
        super().done(result)
