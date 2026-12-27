import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.uk_weather_warnings import WarningsFeed,WarningEntry
from argus_assistant.uk_weather_warnings_ui import UKWarningsDialog

def test_explicit_weather_feed_consent_and_attribution(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/"app"))
    calls=[]
    class Client:
        def fetch(self,region,approved=False):
            calls.append((region,approved))
            return WarningsFeed(region,"2026-01-01T10:00:00+00:00",(WarningEntry("Example warning","https://weather.metoffice.gov.uk/warnings-and-advice/uk-warnings"),))
    dialog=UKWarningsDialog(runtime,client=Client())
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
        assert calls==[("United Kingdom",True)]
        assert "Met Office website" in dialog.items.toPlainText()
        assert "Example warning" in dialog.items.toPlainText()
        assert "not an active-warning count" in dialog.status.text()
    finally:
        dialog.timer.stop()
        dialog.close()
        runtime.close()
