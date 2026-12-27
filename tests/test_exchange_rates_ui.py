from PySide6.QtWidgets import QMessageBox
from decimal import Decimal
from argus_assistant.exchange_rates import ExchangeDay, ExchangeHistory
from argus_assistant.exchange_rates_ui import ExchangeRatesDialog
from argus_assistant.runtime import Runtime
from argus_assistant.config import Config


def test_reference_history_and_local_conversion(tmp_path,monkeypatch):
    runtime=Runtime.start(Config(tmp_path))
    calls=[]
    class Client:
        def fetch(self,approved=False):
            calls.append(approved)
            return ExchangeHistory((
                ExchangeDay("2026-12-24",(("EUR",Decimal(1)),("GBP",Decimal(".75")),("USD",Decimal("1.5")))),
                ExchangeDay("2026-12-23",(("EUR",Decimal(1)),("GBP",Decimal(".8")),("USD",Decimal("1.2")))),
            ),"2026-12-27T00:00:00+00:00")
    dialog=ExchangeRatesDialog(runtime,client=Client())
    try:
        runtime.config.set_external_allowed(False)
        dialog.collect()
        assert not calls
        runtime.config.set_external_allowed(True)
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        dialog.collect()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert calls==[True] and dialog.table.rowCount()==3
        dialog.amount.setText("100")
        dialog.source.setCurrentText("GBP")
        dialog.target.setCurrentText("USD")
        assert "200.0000" in dialog.result.text()
        dialog.days.setCurrentIndex(1)
        assert "150.0000" in dialog.result.text() and "2026-12-23" in dialog.result.text()
        assert calls==[True]
    finally:
        dialog.close()
        runtime.close()
