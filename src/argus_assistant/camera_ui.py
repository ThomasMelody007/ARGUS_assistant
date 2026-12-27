"""Explicit, time-bounded, in-memory single still capture. No video or microphone."""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QComboBox,QPushButton,QMessageBox


class CameraStillDialog(QDialog):
    def __init__(self,parent=None,media=None,allowed=lambda:False):
        super().__init__(parent)
        self.setWindowTitle("ARGUS · One camera still")
        self.resize(470,220)
        self.media=media
        self.allowed=allowed
        self.devices=[]
        self.camera=self.session=self.capture=None
        self.image=None
        self.requested=False
        self.active=False
        layout=QVBoxLayout(self)
        self.status=QLabel("Camera off. Choose Detect devices to enumerate camera names; this does not open a camera.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.detect=QPushButton("Detect cameras")
        self.detect.clicked.connect(self.discover)
        layout.addWidget(self.detect)
        self.device=QComboBox()
        self.device.setAccessibleName("Camera device")
        layout.addWidget(self.device)
        self.take=QPushButton("Approve and capture one still")
        self.take.setEnabled(False)
        self.take.clicked.connect(self.start)
        layout.addWidget(self.take)
        cancel=QPushButton("Cancel / turn camera off")
        cancel.clicked.connect(self.reject)
        layout.addWidget(cancel)
        self.timeout=QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(lambda:self.failed("Camera timed out and was stopped."))

    def discover(self):
        if self.active:return
        self.devices=[]
        self.device.clear()
        try:
            if self.media is None:
                from PySide6 import QtMultimedia
                self.media=QtMultimedia
            self.devices=list(self.media.QMediaDevices.videoInputs())[:30]
            for device in self.devices:self.device.addItem(device.description())
            self.status.setText(f"{len(self.devices)} camera(s) discovered. Camera off.")
        except Exception:
            self.status.setText("Camera discovery unavailable. Camera off.")
        self.take.setEnabled(bool(self.devices))

    def start(self):
        index=self.device.currentIndex()
        if self.active or not 0<=index<len(self.devices):return
        try:allowed=self.allowed()
        except Exception:allowed=False
        if not allowed:
            self.status.setText("Camera permission disabled in ARGUS Settings.")
            return
        if QMessageBox.question(self,"Approve one camera image",
            "Turn on the selected camera for at most 15 seconds and take one still image into memory? No audio, saved file or AI submission. Review the resulting image separately.",
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        try:allowed=self.allowed()
        except Exception:allowed=False
        if not allowed:
            self.status.setText("Camera permission disabled in ARGUS Settings.")
            return
        try:
            self.requested=False
            self.active=True
            self.take.setEnabled(False)
            self.detect.setEnabled(False)
            self.device.setEnabled(False)
            self.status.setText("Camera requested · waiting for one still · maximum 15 seconds.")
            self.camera=self.media.QCamera(self.devices[index],self)
            self.session=self.media.QMediaCaptureSession(self)
            self.capture=self.media.QImageCapture(self)
            self.session.setCamera(self.camera)
            self.session.setImageCapture(self.capture)
            self.camera.errorOccurred.connect(lambda *_:self.failed("Camera unavailable or access denied. Camera stopped."))
            self.capture.errorOccurred.connect(lambda *_:self.failed("Still capture failed. Camera stopped."))
            self.capture.readyForCaptureChanged.connect(self.ready)
            self.capture.imageCaptured.connect(self.received)
            self.timeout.start(15000)
            self.camera.start()
            if self.active and self.capture.isReadyForCapture():self.ready(True)
        except Exception:
            self.failed("Camera could not be started. Camera stopped.")

    def ready(self,ready):
        if not ready or not self.active or self.requested:return
        self.requested=True
        try:
            if self.capture.capture()<0:self.failed("Camera refused still capture.")
        except Exception:self.failed("Still capture unavailable.")

    def received(self,ident,image):
        if not self.active or not self.requested:return
        if image.isNull() or image.width()*image.height()>24_000_000:
            self.failed("Camera image invalid or too large.")
            return
        self.image=image.copy()
        self.accept()

    def stop(self):
        self.active=False
        self.timeout.stop()
        camera,session,capture=self.camera,self.session,self.capture
        self.camera=self.session=self.capture=None
        if camera is not None:camera.stop()
        if session is not None:
            session.setImageCapture(None)
            session.setCamera(None)
        for obj in (camera,session,capture):
            if obj is not None:obj.deleteLater()

    def failed(self,message):
        if not self.active:return
        self.stop()
        self.status.setText(message)
        self.detect.setEnabled(True)
        self.device.setEnabled(True)
        self.take.setEnabled(bool(self.devices))

    def done(self,result):
        self.stop()
        if result!=QDialog.DialogCode.Accepted:self.image=None
        super().done(result)
