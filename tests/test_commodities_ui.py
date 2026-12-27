from decimal import Decimal
from PySide6.QtWidgets import QMessageBox
from argus_assistant.commodities import CommodityPreview,CommoditySeries,PriceMonth
from argus_assistant.commodities_ui import CommodityDialog
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime


def test_commodity_preview_requires_consent_and_labels_period(tmp_path,monkeypatch):
    runtime=Runtime.start(Config(tmp_path))
    calls=[]
    class Client:
        def fetch(self,approved=False):
            calls.append(approved)
            return CommodityPreview((CommoditySeries("Crude oil, Brent","USD per barrel",
                (PriceMonth("2026-10",Decimal("80")),PriceMonth("2026-11",Decimal("100"))),22),),"2026-12-27T00:00:00+00:00")
    dialog=CommodityDialog(runtime,client=Client())
    try:
        runtime.config.set_external_allowed(False)
        dialog.collect()
        assert not calls
        runtime.config.set_external_allowed(True)
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        dialog.collect()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert calls==[True] and dialog.table.rowCount()==2
        assert "2026-11" in dialog.metrics.text()
        assert "+25.00%" in dialog.metrics.text()
        assert "USD per barrel" in dialog.metrics.text()
    finally:
        dialog.close()
        runtime.close()
