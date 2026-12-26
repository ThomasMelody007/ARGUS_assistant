import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant import voice_ui


def test_microphone_discovery_does_not_record_and_selected_device_is_used(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    calls=[]
    monkeypatch.setattr(voice_ui,"input_devices",lambda:[
        {"index":2,"name":"Available microphone","default":True,"supported":True},
        {"index":4,"name":"Unsupported microphone","default":False,"supported":False}])
    def record(model_dir,cancel,device=None,notify=None):
        calls.append(device)
        notify("Recording microphone locally")
        return "test transcript"
    monkeypatch.setattr(voice_ui,"record_and_transcribe",record)
    page=voice_ui.VoicePage(runtime,lambda _:None)
    try:
        page.model_dir=str(tmp_path)
        page.buttons()
        page.discover()
        page.discovery.result(timeout=5)
        page.poll()
        assert calls==[]
        assert page.microphone.count()==3
        page.microphone.setCurrentIndex(2)
        assert not page.record.isEnabled() and page.file.isEnabled()
        page.microphone.setCurrentIndex(1)
        assert page.record.isEnabled()
        page.start_recording()
        page.future.result(timeout=5)
        page.poll()
        assert calls==[2]
        assert page.text.toPlainText()=="test transcript"
        assert "Microphone off" in page.status.text()
    finally:
        page.timer.stop()
        page.cancel.set()
        page.close()
        runtime.close()
