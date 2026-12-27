from decimal import Decimal
from PySide6.QtWidgets import QMessageBox
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.trade_history import TradeHistory, TradeYear
from argus_assistant.trade_history_ui import TradeHistoryDialog


def test_trade_history_consent_and_coverage(tmp_path, monkeypatch):
    runtime = Runtime.start(Config(tmp_path))
    calls = []
    class Client:
        def fetch(self, country, indicator, approved=False):
            calls.append((country, indicator, approved))
            return TradeHistory(country, indicator, "2026-12-27T00:00:00+00:00", 2016, 2025,
                                (TradeYear(2023, Decimal("100")), TradeYear(2024, Decimal("120"))))
    dialog = TradeHistoryDialog(runtime, client=Client())
    try:
        runtime.config.set_external_allowed(False)
        dialog.collect()
        assert not calls
        runtime.config.set_external_allowed(True)
        monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.No)
        dialog.collect()
        assert not calls
        monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
        dialog.collect()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert calls == [("WLD", "IS.SHP.GOOD.TU", True)]
        assert dialog.table.rowCount() == 2
        assert "2024" in dialog.status.text() and "Missing years: 8/10" in dialog.status.text()
        assert "+20.00 TEU" in dialog.status.text()
    finally:
        dialog.close()
        runtime.close()
