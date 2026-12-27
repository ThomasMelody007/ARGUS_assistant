"""Local map rendering; no remote tiles, scripts or location permissions."""
import json
from pathlib import Path
import time

from PySide6.QtCore import QPointF, Qt, Signal, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QCheckBox, QDialog, QHBoxLayout, QLabel, QListWidget,
                               QMessageBox, QPushButton, QVBoxLayout, QWidget)
from .earthquakes import EarthquakeClient


class MapCanvas(QWidget):
    selected = Signal(int)

    def __init__(self):
        super().__init__()
        self.setMinimumSize(400, 220)
        self.setAccessibleName("Earthquake map; select events in the adjacent list using the keyboard")
        self.events = ()
        self.zoom = 1.0
        self.offset = QPointF()
        self.start = None
        self.last = None
        self.active = -1
        self.land = QPainterPath()
        self.land.setFillRule(Qt.FillRule.OddEvenFill)
        for polygon in json.loads(Path(__file__).with_name("assets").joinpath("world_land.json").read_text(encoding="utf-8")):
            for ring in polygon:
                if not ring:
                    continue
                self.land.moveTo(ring[0][0], -ring[0][1])
                for lon, lat in ring[1:]:
                    self.land.lineTo(lon, -lat)
                self.land.closeSubpath()

    def scale(self):
        return min(self.width()/360, self.height()/180) * self.zoom

    def position(self, quake):
        return QPointF(self.width()/2, self.height()/2) + self.offset + QPointF(
            quake.longitude*self.scale(), -quake.latitude*self.scale())

    def reset_view(self):
        self.zoom = 1.0
        self.offset = QPointF()
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor("#091722"))
        p.save()
        p.translate(self.width()/2+self.offset.x(), self.height()/2+self.offset.y())
        p.scale(self.scale(), self.scale())
        pen = QPen(QColor("#213849"))
        pen.setCosmetic(True)
        p.setPen(pen)
        for lon in range(-180, 181, 30):
            p.drawLine(QPointF(lon, -90), QPointF(lon, 90))
        for lat in range(-90, 91, 30):
            p.drawLine(QPointF(-180, lat), QPointF(180, lat))
        p.setBrush(QColor("#173a46"))
        p.drawPath(self.land)
        p.restore()
        for i in reversed(range(len(self.events))):
            quake = self.events[i]
            color = QColor(quake.marker_color if hasattr(quake,"marker_color") else ("#ff9966" if quake.magnitude >= 4.5 else "#64d8d0"))
            p.setBrush(color)
            p.setPen(QPen(QColor("#ffffff") if i == self.active else QColor("#091722"), 2))
            radius = 9 if i == self.active else (quake.marker_size if hasattr(quake,"marker_size") else (5 if quake.magnitude >= 4.5 else 4))
            p.drawEllipse(self.position(quake), radius, radius)
        p.end()

    def wheelEvent(self, event):
        old = self.zoom
        self.zoom = min(12.0, max(1.0, old * (1.25 if event.angleDelta().y() > 0 else 0.8)))
        anchor = event.position() - QPointF(self.width()/2, self.height()/2)
        self.offset = anchor + (self.offset-anchor)*(self.zoom/old)
        if self.zoom == 1:
            self.offset = QPointF()
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.start = self.last = event.position()

    def mouseMoveEvent(self, event):
        if self.last is not None:
            self.offset += event.position() - self.last
            self.last = event.position()
            self.update()

    def mouseReleaseEvent(self, event):
        if self.start is None:
            return
        if (event.position()-self.start).manhattanLength() < 5:
            hits = [(self.position(q)-event.position()).manhattanLength() for q in self.events]
            if hits and min(hits) < 12:
                self.selected.emit(hits.index(min(hits)))
        self.start = self.last = None


class EarthquakeMapDialog(QDialog):
    def __init__(self, runtime, parent=None, client=None):
        super().__init__(parent)
        self.runtime, self.client = runtime, client or EarthquakeClient()
        self.snapshot = self.future = self.last_request = None
        self.setWindowTitle("ARGUS · Global seismic intelligence")
        self.resize(1050, 640)
        layout = QVBoxLayout(self)
        self.status = QLabel("USGS rolling 24-hour M2.5+ earthquake reports. No data requested yet.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        controls = QHBoxLayout()
        self.fetch = QPushButton("Retrieve USGS reports")
        self.fetch.clicked.connect(self.collect)
        controls.addWidget(self.fetch)
        self.moderate = QCheckBox("M2.5–4.49")
        self.strong = QCheckBox("M4.5+")
        for box in (self.moderate, self.strong):
            box.setChecked(True)
            box.toggled.connect(self.render)
            controls.addWidget(box)
        reset = QPushButton("Reset view")
        controls.addWidget(reset)
        layout.addLayout(controls)
        body = QHBoxLayout()
        self.canvas = MapCanvas()
        reset.clicked.connect(self.canvas.reset_view)
        body.addWidget(self.canvas, 3)
        self.rows = QListWidget()
        body.addWidget(self.rows, 1)
        layout.addLayout(body, 1)
        self.canvas.selected.connect(self.rows.setCurrentRow)
        self.rows.currentRowChanged.connect(self.select)
        self.detail = QLabel("Select an event for its reported magnitude, location and depth.")
        self.detail.setWordWrap(True)
        self.detail.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.detail)
        layout.addWidget(QLabel("Map: Natural Earth (public domain) · scroll to zoom, drag to pan · USGS reports are not predictions."))
        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def collect(self):
        if self.future is not None:
            return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        if self.last_request is not None and time.monotonic()-self.last_request < 60:
            self.status.setText("Allow 60 seconds between requests.")
            return
        if QMessageBox.question(self, "Approve USGS request", "Retrieve the public USGS earthquake feed? No personal information or location is sent.") != QMessageBox.StandardButton.Yes:
            return
        self.last_request = time.monotonic()
        self.snapshot = None
        self.render()
        self.status.setText("Retrieving USGS reports…")
        self.fetch.setEnabled(False)
        self.future = self.runtime.tasks.submit(self.client.fetch_map, approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():
            return
        try:
            self.snapshot = self.future.result()
        except Exception:
            self.snapshot = None
        self.future = None
        self.timer.stop()
        self.fetch.setEnabled(True)
        self.render()
        if self.snapshot is None:
            self.status.setText("USGS unavailable. No event positions inferred.")

    def render(self):
        snapshot = self.snapshot
        events = snapshot.events if snapshot else ()
        self.canvas.events = tuple(q for q in events if
                                   (q.magnitude >= 4.5 and self.strong.isChecked()) or
                                   (q.magnitude < 4.5 and self.moderate.isChecked()))
        self.rows.clear()
        for quake in self.canvas.events:
            self.rows.addItem(f"M{quake.magnitude:.1f} · {quake.place}")
        self.moderate.setText(f"M2.5–4.49 ({sum(q.magnitude < 4.5 for q in events)})")
        self.strong.setText(f"M4.5+ ({sum(q.magnitude >= 4.5 for q in events)})")
        self.select(-1)
        if snapshot:
            self.status.setText(f"{len(self.canvas.events)} visible / {snapshot.reported} reported · {snapshot.omitted} omitted (invalid or missing position/time) · {snapshot.quality}\nFeed: {snapshot.provider_at} · retrieved: {snapshot.retrieved_at}")

    def select(self, index):
        self.canvas.active = index
        self.canvas.update()
        if 0 <= index < len(self.canvas.events):
            q = self.canvas.events[index]
            self.detail.setText(f"M{q.magnitude:.1f} · {q.place}\n{q.latitude:.3f}°, {q.longitude:.3f}° · depth {q.depth:.1f} km · {q.occurred_at}")
        else:
            self.detail.setText("Select an event for details.")

    def done(self, result):
        self.timer.stop()
        super().done(result)
