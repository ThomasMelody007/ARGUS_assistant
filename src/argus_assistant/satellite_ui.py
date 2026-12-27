"""On-demand NASA Earth image viewer; no tracking or remote scripts."""
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt, QTimer
from PySide6.QtGui import QImageReader, QPixmap
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QMessageBox,
                               QPushButton, QSizePolicy, QVBoxLayout)

from .satellite import ATTRIBUTION, SatelliteClient


class SatelliteDialog(QDialog):
    def __init__(self, runtime, parent=None, client=None):
        super().__init__(parent)
        self.runtime = runtime
        self.client = client or SatelliteClient()
        self.future = self.snapshot = self.image = None
        self.mode = None
        self.setWindowTitle("ARGUS · NASA Earth imagery")
        self.resize(760, 680)
        layout = QVBoxLayout(self)
        self.status = QLabel("Request latest available NASA EPIC image metadata. Archival observations, not real-time video.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        row = QHBoxLayout()
        self.fetch = QPushButton("Retrieve image catalogue")
        self.fetch.clicked.connect(self.collect)
        row.addWidget(self.fetch)
        self.choice = QComboBox()
        self.choice.setAccessibleName("NASA image capture timestamp (UTC)")
        self.choice.currentIndexChanged.connect(self.clear_image)
        row.addWidget(self.choice, 1)
        self.load = QPushButton("View selected image")
        self.load.clicked.connect(self.load_image)
        self.load.setEnabled(False)
        row.addWidget(self.load)
        layout.addLayout(row)
        self.preview = QLabel("No image loaded")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumSize(240, 240)
        self.preview.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.preview.setAccessibleName("NASA full-disc Earth image")
        layout.addWidget(self.preview, 1)
        note = QLabel(ATTRIBUTION + "\nCapture times in UTC, may be delayed; imagery is not a hazard overlay or precise local view.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def clear_image(self, *_):
        self.image = None
        self.preview.clear()
        self.preview.setText("No image loaded")
        self.load.setEnabled(self.future is None and self.choice.currentIndex() >= 0)

    def approve(self, label, message):
        if self.future is not None:
            return False
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return False
        return (QMessageBox.question(self, label, message,
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                    QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes
                and self.runtime.config.external_allowed())

    def start(self, mode, operation, *args):
        self.mode = mode
        self.future = self.runtime.tasks.submit(operation, *args, approved=True)
        self.fetch.setEnabled(False)
        self.load.setEnabled(False)
        self.choice.setEnabled(False)
        self.timer.start()

    def collect(self):
        if not self.approve("Approve NASA lookup", "Retrieve latest public NASA EPIC catalogue? No location or personal data is sent."):
            return
        self.snapshot = None
        self.choice.clear()
        self.clear_image()
        self.status.setText("Retrieving NASA image metadata…")
        self.start("catalogue", self.client.fetch)

    def load_image(self):
        if self.snapshot is None or self.choice.currentIndex() < 0:
            return
        selected = self.snapshot.images[self.choice.currentIndex()]
        if not self.approve("Approve NASA image lookup", f"Retrieve the archived JPEG captured at {selected.captured_at}?"):
            return
        self.clear_image()
        self.status.setText("Retrieving NASA image…")
        self.start("image", self.client.image, selected)

    def poll(self):
        if self.future is None or not self.future.done():
            return
        future, self.future = self.future, None
        self.timer.stop()
        try:
            result = future.result()
            if self.mode == "catalogue":
                self.snapshot = result
                for image in result.images:
                    self.choice.addItem(image.captured_at)
                self.status.setText(f"{len(result.images)} captures returned · metadata retrieved {result.retrieved_at}")
            else:
                buffer = QBuffer()
                buffer.setData(QByteArray(result))
                buffer.open(QIODevice.OpenModeFlag.ReadOnly)
                reader = QImageReader(buffer, b"jpeg")
                size = reader.size()
                if not size.isValid() or not (1 <= size.width() <= 2048 and 1 <= size.height() <= 2048):
                    raise ValueError("Unsupported image size")
                image = reader.read()
                if image.isNull():
                    raise ValueError("Invalid NASA image")
                self.image = QPixmap.fromImage(image)
                self.show_image()
                selected = self.snapshot.images[self.choice.currentIndex()]
                self.status.setText(f"NASA EPIC · captured {selected.captured_at} · archival natural colour image")
        except Exception:
            self.clear_image()
            self.status.setText("NASA EPIC unavailable or invalid response; no substitute image displayed.")
        finally:
            self.fetch.setEnabled(True)
            self.choice.setEnabled(True)
            self.load.setEnabled(self.snapshot is not None and self.choice.currentIndex() >= 0)

    def show_image(self):
        if self.image is not None:
            self.preview.setPixmap(self.image.scaled(self.preview.size(),
                                   Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "preview"):
            self.show_image()

    def done(self, result):
        self.timer.stop()
        if self.future is not None:
            self.future.cancel()
        self.future = self.snapshot = None
        self.choice.clear()
        self.clear_image()
        super().done(result)
