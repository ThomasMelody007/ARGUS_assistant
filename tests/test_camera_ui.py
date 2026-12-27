from types import SimpleNamespace
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QMessageBox,QDialog
from argus_assistant.camera_ui import CameraStillDialog
from argus_assistant.local_vision_ui import normalise_image


class Signal:
    def __init__(self):self.callback=None
    def connect(self,callback):self.callback=callback


def test_camera_discovery_approval_capture_and_stop(monkeypatch):
    events=[]
    class Camera:
        def __init__(self,*_):self.errorOccurred=Signal()
        def start(self):events.append("start")
        def stop(self):events.append("stop")
        def deleteLater(self):pass
    class Session:
        def __init__(self,*_):pass
        def setCamera(self,*_):pass
        def setImageCapture(self,*_):pass
        def deleteLater(self):pass
    class Capture:
        def __init__(self,*_):
            self.errorOccurred=Signal()
            self.readyForCaptureChanged=Signal()
            self.imageCaptured=Signal()
        def isReadyForCapture(self):return True
        def capture(self):
            events.append("capture")
            return 1
        def deleteLater(self):pass
    media=SimpleNamespace(QMediaDevices=SimpleNamespace(videoInputs=lambda:[SimpleNamespace(description=lambda:"Fixture")]),
                          QCamera=Camera,QMediaCaptureSession=Session,QImageCapture=Capture)
    dialog=CameraStillDialog(media=media,allowed=lambda:True)
    try:
        dialog.discover()
        assert events==[]
        monkeypatch.setattr(QMessageBox,"question",lambda *_:QMessageBox.StandardButton.No)
        dialog.start()
        assert events==[]
        monkeypatch.setattr(QMessageBox,"question",lambda *_:QMessageBox.StandardButton.Yes)
        dialog.start()
        assert events==["start","capture"] and dialog.active
        dialog.ready(True)
        assert events==["start","capture"]
        source=QImage(20,20,QImage.Format.Format_RGB32)
        source.fill(0)
        source.setText("Private","test")
        dialog.received(1,source)
        assert events==["start","capture","stop"]
        assert not dialog.active and dialog.result()==QDialog.DialogCode.Accepted
        clean,png=normalise_image(dialog.image)
        assert not clean.textKeys() and png.startswith(b"\x89PNG")
    finally:
        dialog.reject()
        dialog.close()


def test_camera_cancel_ignores_late_image():
    dialog=CameraStillDialog()
    dialog.reject()
    source=QImage(20,20,QImage.Format.Format_RGB32)
    dialog.received(1,source)
    assert dialog.image is None and not dialog.active
    dialog.close()

def test_camera_permission_defaults_off_and_cannot_start(tmp_path,monkeypatch):
    from argus_assistant.config import Config
    config=Config(tmp_path)
    assert not config.camera_allowed()
    config.set_camera_allowed(True)
    assert config.camera_allowed()
    config.set_camera_allowed(False)
    dialog=CameraStillDialog(allowed=config.camera_allowed)
    dialog.devices=[object()]
    dialog.device.addItem("Fixture")
    monkeypatch.setattr(QMessageBox,"question",lambda *_:(_ for _ in ()).throw(AssertionError("No capture approval should appear")))
    dialog.start()
    assert not dialog.active and "disabled" in dialog.status.text()
    dialog.reject()
