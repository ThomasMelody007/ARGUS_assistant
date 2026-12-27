import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication,QMessageBox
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

def test_benchmark_manual_consent_never_scheduled(tmp_path,monkeypatch):
    from datetime import datetime,timedelta,timezone
    from argus_assistant.forecast import evaluate_file
    from argus_assistant.forecast_history import ForecastHistory
    from test_preferences import FakeVault
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    source=tmp_path/"research.csv"
    start=datetime(2020,1,1,tzinfo=timezone.utc)
    source.write_text("timestamp,feature,price\n"+"".join(f"{(start+timedelta(days=i)).isoformat()},{i%7},{100+i*.4}\n" for i in range(60)))
    report=evaluate_file(source)
    vault=FakeVault()
    ForecastHistory(tmp_path/"forecast.db",vault).save(report,True)
    accesses=[]
    def credentials():
        accesses.append(True)
        return vault
    monkeypatch.setattr(briefing_ui,"Credentials",credentials)
    page=briefing_ui.BriefingPage(runtime,lambda text:None)
    try:
        for box in page.sections.values():box.setChecked(False)
        page.include_benchmark.setChecked(True)
        page.start(scheduled=True)
        page.future.result(timeout=5)
        page.poll()
        assert not accesses
        assert report["dataset_sha256"] not in page.output.toPlainText()
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.No)
        page.start()
        page.future.result(timeout=5)
        page.poll()
        assert not accesses
        assert not page.include_benchmark.isChecked()
        page.include_benchmark.setChecked(True)
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        page.start()
        page.future.result(timeout=5)
        page.poll()
        assert accesses
        assert report["dataset_sha256"] in page.output.toPlainText()
        assert "not live or a forecast" in page.output.toPlainText()
        assert not page.include_benchmark.isChecked()
    finally:
        page.timer.stop()
        page.close()
        runtime.close()


def test_briefing_read_approval_and_lock_discards_pending(tmp_path,monkeypatch):
    from concurrent.futures import Future
    runtime=Runtime.start(Config(tmp_path))
    calls=[]
    page=briefing_ui.BriefingPage(runtime,lambda _:None,read_callback=lambda text:calls.append(text) or "Submitted")
    try:
        page.output.setPlainText("Fixture briefing")
        monkeypatch.setattr(QMessageBox,"question",lambda *_:QMessageBox.StandardButton.No)
        page.read_current()
        assert not calls
        monkeypatch.setattr(QMessageBox,"question",lambda *_:QMessageBox.StandardButton.Yes)
        page.read_current()
        assert calls==["Fixture briefing"]
        page.future=Future()
        page.future.set_result("Late private result")
        page.set_workspace_locked(True)
        page.set_workspace_locked(False)
        page.poll()
        assert not page.output.toPlainText()
        page.set_workspace_locked(True)
        page.start(scheduled=True)
        assert page.future is None
        page.read_current()
        assert len(calls)==1
    finally:
        page.timer.stop()
        page.close()
        runtime.close()
