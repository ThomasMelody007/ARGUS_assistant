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


def test_voice_privacy_stops_and_prevents_audio(tmp_path):
    from types import SimpleNamespace
    from unittest.mock import Mock
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    page=voice_ui.VoicePage(runtime,lambda _:None)
    page.speaker=Mock()
    page.voice_list=[object()]
    try:
        page.model_dir=str(tmp_path)
        page.buttons()
        page.speech_state(SimpleNamespace(name="Speaking"))
        assert "Speaking locally" in page.speech_status.text()
        page.set_workspace_locked(True)
        assert page.cancel.is_set() and not page.record.isEnabled()
        page.speaker.stop.assert_called_once()
        page.say()
        page.speaker.say.assert_not_called()
        page.set_workspace_locked(False)
        assert page.record.isEnabled()
        # Unlock never restarts audio.
        page.speaker.say.assert_not_called()
    finally:
        page.timer.stop()
        page.close()
        runtime.close()


def test_hold_to_talk_releases_and_never_restarts(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    calls=[]
    def record(model_dir,cancel,device=None,notify=None):
        calls.append("started")
        assert cancel.wait(5)
        return ""
    monkeypatch.setattr(voice_ui,"record_and_transcribe",record)
    page=voice_ui.VoicePage(runtime,lambda _:None)
    try:
        page.model_dir=str(tmp_path)
        page.buttons()
        assert page.ptt.isEnabled()
        page.start_push_to_talk()
        assert page.ptt_active and page.ptt.isEnabled() and not page.record.isEnabled()
        page.release_push_to_talk()
        assert page.cancel.is_set()
        page.future.result(timeout=6)
        page.poll()
        assert calls==["started"]
        assert not page.ptt_active and page.ptt.isEnabled()
    finally:
        page.timer.stop()
        page.cancel.set()
        page.close()
        runtime.close()


def test_voice_local_question_and_answer_handoff_are_explicit(tmp_path):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    calls=[]
    page=voice_ui.VoicePage(runtime,lambda _:None,lambda text:(calls.append(text) or "Submitted"),lambda:"Local answer")
    try:
        page.text.setPlainText("What is on my schedule?")
        assert calls==[]
        page.ask_current()
        assert calls==["What is on my schedule?"]
        page.load_answer()
        assert page.text.toPlainText()=="Local answer"
        assert page.speaker is None
        page.set_workspace_locked(True)
        page.ask_current()
        assert len(calls)==1
    finally:
        page.timer.stop()
        page.close()
        runtime.close()


def test_microphone_master_permission_preserves_wav(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    page=voice_ui.VoicePage(runtime,lambda _:None)
    try:
        page.model_dir=str(tmp_path)
        runtime.config.set_microphone_allowed(False)
        page.buttons()
        assert not page.record.isEnabled() and not page.wake_button.isEnabled()
        assert not page.session_button.isEnabled() and page.file.isEnabled()
        page.start_recording()
        assert page.future is None
        runtime.config.set_microphone_allowed(True)
        page.buttons()
        assert page.record.isEnabled()
        page.revoke_microphone()
        assert not page.record.isEnabled() and page.cancel.is_set()
    finally:
        page.timer.stop()
        page.close()
        runtime.close()

def test_voice_core_follows_reported_state_and_hides_timer(tmp_path):
    from types import SimpleNamespace
    runtime=Runtime.start(Config(tmp_path))
    page=voice_ui.VoicePage(runtime,lambda _:None)
    try:
        assert page.core.phase=="idle"
        page.speech_state(SimpleNamespace(name="Speaking"))
        assert page.core.phase=="speaking"
        assert not page.core.timer.isActive()
        page.show()
        assert page.core.timer.isActive()
        page.hide()
        assert not page.core.timer.isActive()
        page.set_workspace_locked(True)
        assert page.core.phase=="locked"
    finally:
        page.timer.stop()
        page.close()
        runtime.close()


def test_capture_interrupts_speech_and_speech_cannot_overlap_recognition(tmp_path,monkeypatch):
    from unittest.mock import Mock
    from types import SimpleNamespace
    runtime=Runtime.start(Config(tmp_path))
    page=voice_ui.VoicePage(runtime,lambda _:None)
    page.speaker=Mock()
    page.voice_list=[object()]
    calls=[]
    page.speaker.stop.side_effect=lambda:calls.append("stop")
    def record(*args,**kwargs):
        calls.append("record")
        return "Question"
    monkeypatch.setattr(voice_ui,"record_and_transcribe",record)
    try:
        page.model_dir=str(tmp_path)
        page.buttons()
        assert "submitted" in page.speak_text("First reply")
        assert "busy" in page.speak_text("Duplicate reply")
        page.start_recording()
        page.future.result(timeout=5)
        assert calls==["stop","record"]
        assert "busy" in page.speak_text("During capture")
        page.poll()
        assert "submitted" in page.speak_text("Reviewed reply")
        page.speech_state(SimpleNamespace(name="Paused"))
        assert "busy" in page.speak_text("While paused")
        page.speech_state(SimpleNamespace(name="Ready"))
        assert not page.speaking
        assert page.speaker.say.call_count==2
    finally:
        page.timer.stop()
        page.close()
        runtime.close()
