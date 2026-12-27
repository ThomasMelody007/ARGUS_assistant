from PySide6.QtWidgets import QMessageBox
from argus_assistant.investments import Portfolio
from argus_assistant.portfolio_exposure_ui import ExposureDialog
from test_investments import Vault


def test_reviewed_sector_classification_and_partial_scenario(tmp_path, monkeypatch):
    portfolio = Portfolio(tmp_path/"portfolio.db", Vault())
    stock = portfolio.add("TEST", "Stock", "GBP", "1", "10", "100")
    portfolio.add("FUND", "ETF", "GBP", "1", "10", "50")
    dialog = ExposureDialog(portfolio)
    try:
        assert dialog.holdings.count()==1
        dialog.sector.setCurrentIndex(dialog.sector.findData("Technology"))
        monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.No)
        dialog.classify()
        assert next(h for h in portfolio.holdings() if h["id"]==stock).get("sector") is None
        monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
        dialog.classify()
        dialog.selected.setCurrentText("Technology")
        dialog.shock.setValue(-10)
        dialog.render()
        assert "Technology: 100.00" in dialog.output.toPlainText()
        assert "Unclassified / no look-through: 50.00" in dialog.output.toPlainText()
        assert "hypothetical change -10.00" in dialog.output.toPlainText()
    finally:
        dialog.close()
