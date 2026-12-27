import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.runtime import Runtime
from argus_assistant.config import Config
from argus_assistant.space_weather import SpaceWeather,KpReading
from argus_assistant.space_weather_ui import SpaceWeatherDialog

def test_space_weather_approval_and_exact_status(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/"app"))
    calls=[]
    class Client:
        def fetch(self,approved=False):
            calls.append(approved)
            return SpaceWeather("2026-01-01T12:00:00+00:00",(KpReading("2026-01-01T09:00:00+00:00",4.67,8),),"Latest published estimate")
    dialog=SpaceWeatherDialog(runtime,client=Client())
    try:
        monkeypatch.setattr(runtime.config,"external_allowed",lambda:False)
        dialog.collect()
        assert not calls
        monkeypatch.setattr(runtime.config,"external_allowed",lambda:True)
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.No)
        dialog.collect()
        assert not calls
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        dialog.collect()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert calls==[True]
        assert dialog.table.item(0,1).text()=="4.67"
        assert "no local impact inferred" in dialog.status.text()
    finally:
        dialog.timer.stop()
        dialog.close()
        runtime.close()
