import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.economic_ui import EconomicDialog
from argus_assistant.economic_data import EconomicPoint

def test_economic_collection_permission_and_cached_failure(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    calls=[]
    stamp="2026-12-27T12:00:00+00:00"
    def fetch(self,key,approved=False):
        assert approved is True
        calls.append(key)
        if key=="GDP":raise RuntimeError("unavailable")
        return [EconomicPoint(key,"CPI","2026 NOV","3.0","2026-12-16T00:00:00+00:00",stamp,"https://www.ons.gov.uk/fixture")]
    monkeypatch.setattr("argus_assistant.economic_ui.EconomicClient.fetch",fetch)
    dialog=EconomicDialog(runtime)
    try:
        dialog.collect()
        assert calls==[] and dialog.future is None
        runtime.config.set_external_allowed(True)
        dialog.collect()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert dialog.table.item(0,1).text()=="3.0"
        assert dialog.store.latest_release("CPI")[0].period=="2026 NOV"
        dialog.collect()
        assert calls==["CPI"]
        dialog.series.setCurrentIndex(1)
        dialog.collect()
        try:dialog.future.result(timeout=5)
        except RuntimeError:pass
        dialog.poll()
        assert "not refreshed" in dialog.status.text()
        assert dialog.table.rowCount()==0
        dialog.series.setCurrentIndex(0)
        assert dialog.table.rowCount()==1
    finally:
        dialog.timer.stop()
        dialog.close()
        runtime.close()
