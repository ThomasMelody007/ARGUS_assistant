import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from datetime import datetime,timezone
from PySide6.QtWidgets import QApplication
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.osiris import Observation,ObservationStore
from argus_assistant import osiris_ui


def test_public_intelligence_permissions_history_and_failure(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    calls=[]
    stamp=datetime.now(timezone.utc).isoformat()
    def quakes(self,*,approved=False):
        assert approved is True
        calls.append("USGS")
        return [Observation("USGS reported earthquakes",2,stamp,stamp,"USGS","reported")]
    def unavailable(self,*,approved=False):
        assert approved is True
        calls.append("CISA")
        raise RuntimeError("provider unavailable")
    monkeypatch.setattr(osiris_ui.EarthquakeClient,"fetch",quakes)
    monkeypatch.setattr(osiris_ui.CyberCatalogClient,"fetch",unavailable)
    def disaster(self,*,approved=False):
        assert approved is True
        calls.append("GDACS")
        return [Observation("GDACS reported floods",3,stamp,stamp,"GDACS","reported")]
    monkeypatch.setattr(osiris_ui.DisasterClient,"fetch",disaster)
    page=osiris_ui.IntelligencePage(runtime)
    try:
        page.collect_usgs()
        page.collect_cyber()
        page.collect_disaster()
        assert calls==[] and page.future is None
        assert "disabled" in page.status.text()
        runtime.config.set_external_allowed(True)
        page.collect_usgs()
        page.future.result(timeout=5)
        page.poll()
        assert page.table.rowCount()==1
        assert page.table.item(0,0).text()=="USGS reported earthquakes"
        assert ObservationStore(tmp_path/"osiris.db").history("USGS reported earthquakes")[0].count==2
        page.collect_usgs()
        assert calls==["USGS"]
        page.collect_cyber()
        try:
            page.future.result(timeout=5)
        except RuntimeError:
            pass
        page.poll()
        assert calls==["USGS","CISA"]
        assert page.table.rowCount()==0
        assert "no fabricated counts" in page.status.text()
        page.collect_disaster()
        page.future.result(timeout=5)
        page.poll()
        assert calls==["USGS","CISA","GDACS"]
        assert page.table.item(0,0).text()=="GDACS reported floods"
        assert ObservationStore(tmp_path/"osiris.db").history("GDACS reported floods")[0].count==3
    finally:
        page.timer.stop()
        page.close()
        runtime.close()


def test_history_view_filters_source(tmp_path):
    from argus_assistant.intelligence_history_ui import IntelligenceHistoryPage
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    stamp=datetime.now(timezone.utc).isoformat()
    ObservationStore(tmp_path/"osiris.db").append([Observation("Count",2,stamp,stamp,"A","reported"),
                                                   Observation("Count",3,stamp,stamp,"B","reported")])
    page=IntelligenceHistoryPage(runtime)
    try:
        page.refresh()
        assert page.metric.count()==2
        i=next(i for i,source in enumerate(page.sources) if source[1]=="B")
        assert i>=0
        page.metric.setCurrentIndex(i)
        assert page.table.rowCount()==1
        assert page.table.item(0,1).text()=="3"
    finally:
        page.close()
        runtime.close()


def test_research_calibration_shows_band_and_coverage(tmp_path,monkeypatch):
    from datetime import timedelta
    from argus_assistant import forecast_ui
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    dataset=tmp_path/"series.csv"
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    dataset.write_text("timestamp,feature,price\n"+"\n".join(
        f"{(start+timedelta(days=i)).isoformat()},{i%7},{100+i*.4}" for i in range(60)),encoding="utf-8")
    monkeypatch.setattr(forecast_ui.QFileDialog,"getOpenFileName",lambda *args:(str(dataset),"CSV"))
    page=forecast_ui.ForecastPage(runtime)
    try:
        page.run()
        page.future.result(timeout=5)
        page.poll()
        assert "calibration target" in page.metrics.text()
        assert "observed holdout coverage" in page.metrics.text()
        assert page.table.columnCount()==6
        assert page.table.rowCount()>0
        assert "not a guarantee" in page.status.text()
    finally:
        page.timer.stop()
        page.close()
        runtime.close()


def test_history_align_and_export_price_csv(tmp_path,monkeypatch):
    from argus_assistant import intelligence_history_ui
    from argus_assistant.forecast import load_series
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    stamp="2026-12-26T10:00:00+00:00"
    ObservationStore(tmp_path/"osiris.db").append([Observation("Count",5,stamp,stamp,"USGS","reported")])
    price=tmp_path/"prices.csv"
    price.write_text("timestamp,price\n2026-12-26T09:59:00Z,99\n2026-12-26T10:01:00Z,100\n",encoding="utf-8")
    output=tmp_path/"aligned.csv"
    monkeypatch.setattr(intelligence_history_ui.QFileDialog,"getOpenFileName",lambda *args:(str(price),"CSV"))
    monkeypatch.setattr(intelligence_history_ui.QFileDialog,"getSaveFileName",lambda *args:(str(output),"CSV"))
    page=intelligence_history_ui.IntelligenceHistoryPage(runtime)
    try:
        page.refresh()
        page.export()
        rows=load_series(output)
        assert len(rows)==1 and rows[0].feature==5 and rows[0].price==100
        assert "Exported 1 of 2" in page.status.text()
        original=output.read_bytes()
        page.export()
        assert output.read_bytes()==original
        assert "already exists" in page.status.text()
    finally:
        page.close()
        runtime.close()


def test_intelligence_forecast_is_lazy_and_privacy_clears_pending_report(tmp_path,monkeypatch):
    from concurrent.futures import Future
    from PySide6.QtWidgets import QDialog
    from argus_assistant.osiris_ui import IntelligencePage
    from argus_assistant.runtime import Runtime
    from argus_assistant.config import Config
    runtime=Runtime.start(Config(tmp_path))
    page=IntelligencePage(runtime)
    try:
        assert page.forecast_dialog is None
        monkeypatch.setattr(QDialog,"exec",lambda self:QDialog.DialogCode.Accepted)
        page.open_forecast()
        dialog=page.forecast_dialog
        assert dialog is not None and not page.forecast_page.timer.isActive()
        page.open_forecast()
        assert page.forecast_dialog is dialog
        future=Future()
        assert future.set_running_or_notify_cancel()
        page.forecast_page.future=future
        page.forecast_page.last_report={"private":"fixture"}
        page.set_workspace_locked(True)
        page.set_workspace_locked(False)
        future.set_result({"private":"late"})
        page.forecast_page.poll()
        assert page.forecast_page.last_report is None
        assert page.forecast_page.table.rowCount()==0
        assert page.forecast_page.run_button.isEnabled()
    finally:
        page.timer.stop()
        page.close()
        runtime.close()
