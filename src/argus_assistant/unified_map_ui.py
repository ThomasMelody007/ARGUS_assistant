"""Source-separated native natural hazard workspace; no automatic retrieval."""
import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QCheckBox, QDialog, QGridLayout, QHBoxLayout, QLabel,
                               QListWidget, QMessageBox, QPushButton, QVBoxLayout)

from .disaster_map import KINDS
from .disasters import DisasterClient
from .earthquake_map_ui import MapCanvas
from .earthquakes import EarthquakeClient


class UnifiedHazardDialog(QDialog):
    def __init__(self, runtime, parent=None, clients=None):
        super().__init__(parent)
        self.runtime = runtime
        self.clients = clients if clients is not None else {
            "USGS": EarthquakeClient(), "GDACS": DisasterClient()
        }
        self.snapshots = {}
        self.futures = {}
        self.last_request = {}
        self.setWindowTitle("ARGUS · Global intelligence | Natural hazards")
        self.resize(1120, 720)
        layout = QVBoxLayout(self)
        self.status = {}
        self.fetch = {}
        for source in self.clients:
            row = QHBoxLayout()
            button = QPushButton(f"Retrieve {source}")
            button.clicked.connect(lambda checked=False, s=source: self.collect(s))
            self.fetch[source] = button
            row.addWidget(button)
            label = QLabel(f"{source}: not requested")
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            self.status[source] = label
            row.addWidget(label, 1)
            layout.addLayout(row)
        filters = QGridLayout()
        self.labels = {
            "USGS-small": "USGS M2.5–<4.5",
            "USGS-large": "USGS M4.5+",
            **{f"GDACS-{code}": f"GDACS {name}" for code, name in KINDS.items()},
        }
        self.layers = {}
        for index, (key, name) in enumerate(self.labels.items()):
            check = QCheckBox(name)
            check.setChecked(True)
            self.layers[key] = check
            filters.addWidget(check, index // 4, index % 4)
        layout.addLayout(filters)
        controls = QHBoxLayout()
        reset = QPushButton("Reset view")
        globe = QCheckBox("Globe view")
        self.globe_toggle=globe
        controls.addWidget(reset)
        controls.addWidget(globe)
        controls.addStretch()
        layout.addLayout(controls)
        body = QHBoxLayout()
        self.canvas = MapCanvas()
        self.canvas.setAccessibleName("Natural hazard map; choose reports from the adjacent list")
        self.rows = QListWidget()
        body.addWidget(self.canvas, 3)
        body.addWidget(self.rows, 2)
        layout.addLayout(body, 1)
        reset.clicked.connect(self.canvas.reset_view)
        globe.toggled.connect(self.canvas.set_globe)
        self.rows.currentRowChanged.connect(self.select)
        self.canvas.selected.connect(self.rows.setCurrentRow)
        self.detail = QLabel()
        self.detail.setTextFormat(Qt.TextFormat.PlainText)
        self.detail.setWordWrap(True)
        layout.addWidget(self.detail)
        note = QLabel("USGS rolling 24h and GDACS recent reports have different coverage; the same event may appear twice. "
                      "Counts are valid mapped points per source, never a combined event total. "
                      "USGS teal/orange = magnitude band; GDACS green/orange/red = alert. Map: Natural Earth.")
        note.setWordWrap(True)
        layout.addWidget(note)
        for check in self.layers.values():
            check.toggled.connect(self.render)
        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)
        self.visible_reports = ()
        self.render()

    def collect(self, source):
        if source not in self.clients or source in self.futures:
            return
        if not self.runtime.config.external_allowed():
            self.status[source].setText(f"{source}: external connections disabled in Settings.")
            return
        if source in self.last_request and time.monotonic() - self.last_request[source] < 60:
            return
        if QMessageBox.question(self, f"Approve {source} request",
                                f"Retrieve the public {source} feed? No personal data or location is sent.",
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        self.last_request[source] = time.monotonic()
        self.snapshots.pop(source, None)
        self.render()
        self.fetch[source].setEnabled(False)
        self.status[source].setText(f"{source}: retrieving…")
        try:
            self.futures[source] = self.runtime.tasks.submit(self.clients[source].fetch_map, approved=True)
        except Exception:
            self.fetch[source].setEnabled(True)
            self.status[source].setText(f"{source}: request unavailable.")
            return
        self.timer.start()

    def poll(self):
        changed = False
        for source, future in list(self.futures.items()):
            if not future.done():
                continue
            del self.futures[source]
            self.fetch[source].setEnabled(True)
            try:
                self.snapshots[source] = future.result()
            except Exception:
                self.status[source].setText(f"{source}: unavailable; no points inferred.")
            else:
                snapshot = self.snapshots[source]
                self.status[source].setText(
                    f"{source}: {len(snapshot.events)} mapped / {snapshot.reported} reported · "
                    f"{snapshot.omitted} omitted · {snapshot.quality}\n"
                    f"Provider: {snapshot.provider_at or 'unavailable'} · retrieved: {snapshot.retrieved_at}"
                )
            changed = True
        if changed:
            self.render()
        if not self.futures:
            self.timer.stop()

    def render(self):
        reports = []
        for source, snapshot in self.snapshots.items():
            for event in snapshot.events:
                key = ("USGS-large" if event.magnitude >= 4.5 else "USGS-small") if source == "USGS" else f"GDACS-{event.kind}"
                reports.append((source, key, event))
        for key, check in self.layers.items():
            source = key.split("-", 1)[0]
            count = sum(report[1] == key for report in reports)
            check.setText(f"{self.labels[key]} ({count if source in self.snapshots else '—'})")
        self.visible_reports = tuple(r for r in reports if self.layers[r[1]].isChecked())
        self.canvas.events = tuple(r[2] for r in self.visible_reports)
        self.rows.clear()
        for source, key, event in self.visible_reports:
            self.rows.addItem(f"USGS · M{event.magnitude:g} · {event.place}" if source == "USGS"
                              else f"GDACS · {KINDS[event.kind]} · {event.alert} · {event.description}")
        self.select(-1)

    def select(self, index):
        self.canvas.active = index
        self.canvas.update()
        if not 0 <= index < len(self.visible_reports):
            self.detail.setText("Select a report to view source-specific details.")
            return
        source, _, event = self.visible_reports[index]
        if source == "USGS":
            description = (f"USGS · M{event.magnitude:g} · {event.place} · depth {event.depth:g} km\n"
                           f"Occurred: {event.occurred_at}")
        else:
            description = f"GDACS · {KINDS[event.kind]} · {event.alert} alert · {event.description}"
        self.detail.setText(f"{description}\nReported point: {event.latitude:.3f}°, {event.longitude:.3f}° · ID: {event.ident}")

    def done(self, result):
        self.timer.stop()
        for future in self.futures.values():
            future.cancel()
        self.futures.clear()
        self.snapshots.clear()
        super().done(result)
