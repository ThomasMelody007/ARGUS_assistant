import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.storage import get_setting
from argus_assistant import briefing_ui


def test_briefing_disabled_sections_and_saved_preferences(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    calls=[]
    def unavailable():
        calls.append('credentials')
        raise RuntimeError('Should not be accessed')
    monkeypatch.setattr(briefing_ui,'Credentials',unavailable)
    page=briefing_ui.BriefingPage(runtime,lambda text:None)
    try:
        for box in page.sections.values():box.setChecked(False)
        page.compact.setChecked(True)
        page.start()
        page.future.result(timeout=5)
        page.poll()
        assert calls==[]
        assert 'Daily briefing' in page.output.toPlainText()
        assert 'System:' not in page.output.toPlainText()
        assert 'Planner:' not in page.output.toPlainText()
        assert get_setting(runtime.config.database,'briefing_section_planner')=='false'
        assert get_setting(runtime.config.database,'briefing_compact')=='true'
    finally:
        page.timer.stop()
        page.close()
        runtime.close()


def test_global_briefing_is_opt_in_and_reads_saved_counts(tmp_path):
    from datetime import datetime,timezone
    from argus_assistant.osiris import ObservationStore,Observation
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    stamp=datetime.now(timezone.utc).isoformat()
    ObservationStore(tmp_path/"osiris.db").append([Observation("USGS test",2,stamp,stamp,"USGS","reported")])
    page=briefing_ui.BriefingPage(runtime,lambda text:None)
    try:
        assert not page.sections["intelligence"].isChecked()
        for box in page.sections.values():box.setChecked(False)
        page.sections["intelligence"].setChecked(True)
        page.start()
        page.future.result(timeout=5)
        page.poll()
        assert "USGS test: 2" in page.output.toPlainText()
        assert "not live" in page.output.toPlainText()
    finally:
        page.timer.stop()
        page.close()
        runtime.close()
