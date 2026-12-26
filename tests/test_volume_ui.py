import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.windows_volume import VolumeState,VolumeUnavailable
from argus_assistant.volume_ui import VolumeDialog

def test_volume_confirmation_and_readback(tmp_path,monkeypatch):
    calls=[]
    monkeypatch.setattr("argus_assistant.volume_ui.read_volume",lambda:VolumeState("device","Fixture",25,False))
    def change(device,value,approved=False):
        calls.append((device,value,approved))
        return VolumeState(device,"Fixture",float(value),False)
    monkeypatch.setattr("argus_assistant.volume_ui.set_volume",change)
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    dialog=VolumeDialog(runtime)
    try:
        dialog.future.result(timeout=5)
        dialog.poll()
        assert dialog.level.value()==25
        dialog.level.setValue(40)
        monkeypatch.setattr(QMessageBox,"exec",lambda self:QMessageBox.StandardButton.No)
        dialog.apply_level()
        assert calls==[] and dialog.future is None
        monkeypatch.setattr(QMessageBox,"exec",lambda self:QMessageBox.StandardButton.Yes)
        dialog.apply_level()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert calls==[("device",40,True)]
        assert "40%" in dialog.status.text()
        assert dialog.apply.isEnabled()
    finally:
        dialog.timer.stop()
        dialog.close()
        runtime.close()

def test_no_endpoint_keeps_changes_disabled(tmp_path,monkeypatch):
    def unavailable():
        raise VolumeUnavailable("No default audio output")
    monkeypatch.setattr("argus_assistant.volume_ui.read_volume",unavailable)
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    dialog=VolumeDialog(runtime)
    try:
        try:
            dialog.future.result(timeout=5)
        except VolumeUnavailable:
            pass
        dialog.poll()
        assert not dialog.apply.isEnabled()
        assert not dialog.mute.isEnabled()
        assert "No default audio output" in dialog.status.text()
    finally:
        dialog.timer.stop()
        dialog.close()
        runtime.close()
