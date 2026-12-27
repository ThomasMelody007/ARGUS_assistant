from PySide6.QtWidgets import QMessageBox
from argus_assistant.investments import Portfolio
from argus_assistant.portfolio_history import valuation_history
from argus_assistant.portfolio_history_ui import PortfolioHistoryDialog
from test_goals import Vault


def test_portfolio_snapshot_capture_and_delete(tmp_path,monkeypatch):
    portfolio=Portfolio(tmp_path/"investments.db",Vault())
    portfolio.add("AAA","Stock","GBP","2","10","15")
    portfolio.add("BBB","ETF","GBP","1","10")
    dialog=PortfolioHistoryDialog(portfolio)
    try:
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.No)
        dialog.save.click()
        assert not valuation_history(portfolio)
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        dialog.save.click()
        assert dialog.rows.count()==1
        assert dialog.currency.currentText()=="GBP"
        assert len(dialog.chart.points)==1
        assert dialog.chart.points[0][1]==30
        assert not dialog.chart.grab().isNull()
        dialog.rows.setCurrentRow(0)
        assert "GBP 30 recorded priced value" in dialog.detail.toPlainText()
        assert "1 unpriced excluded" in dialog.detail.toPlainText()
        dialog.remove.click()
        assert not valuation_history(portfolio)
        assert not dialog.chart.points
        assert len(portfolio.holdings())==2
    finally:
        dialog.close()
