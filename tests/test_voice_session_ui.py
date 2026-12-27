import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.voice_session_ui import VoiceSessionDialog

def test_three_turn_session_stops_without_fourth_listen(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    calls=[]
    class Provider:
        def models(self):return ["fixture"]
        def stream(self,model,messages,cancel):yield "Local answer"
    def listen(*args,**kwargs):
        calls.append(True)
        return "Fixture question"
    monkeypatch.setattr("argus_assistant.voice_session_ui.listen_for_wake",listen)
    monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
    dialog=VoiceSessionDialog(runtime,"fixture","hey argus",None,provider=Provider())
    try:
        dialog.model.setText("fixture")
        dialog.consent.setChecked(True)
        dialog.spoken.setChecked(False)
        dialog.start()
        for _ in range(7):
            dialog.future.result(timeout=5)
            dialog.poll()
        assert dialog.phase=="idle"
        assert len(calls)==3
        assert len(dialog.history)==6
        assert dialog.cancel.is_set()
    finally:
        dialog.close()
        runtime.close()
