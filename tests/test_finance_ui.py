import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from argus_assistant.finance import Ledger
from argus_assistant.finance_ui import FinancePage

class Vault:
    def __init__(self):
        self.data = {}
    def get(self,key):
        return self.data.get(key)
    def store(self,key,value):
        self.data[key] = value

def test_manual_account_and_transaction(tmp_path):
    app = QApplication.instance() or QApplication([])
    ledger = Ledger(tmp_path/"finance.db",Vault())
    page = FinancePage(None, ledger)
    try:
        page.account_name.setText("Cash")
        page.opening.setText("10")
        page.add_account()
        assert page.accounts.count() == 1
        page.description.setText("Food")
        page.amount.setText("-2")
        page.add_tx()
        assert page.table.rowCount() == 1
        assert "8.00" in page.accounts.currentText()
    finally:
        page.close()


def test_category_opt_in(tmp_path):
    app = QApplication.instance() or QApplication([])
    ledger = Ledger(tmp_path/"finance.db", Vault())
    account = ledger.add_account("Cash")
    ledger.add_transaction(account,"2000-01-01","Coffee","-2","Food")
    page=FinancePage(None,ledger)
    try:
        page.refresh()
        assert not page.auto_category.isChecked()
        page.auto_category.setChecked(True)
        page.description.setText("coffee")
        page.amount.setText("-3")
        page.add_tx()
        assert page.table.item(0,2).text()=="Food (suggested)"
        assert page.category.text()==""
    finally:
        page.close()


def test_spending_review(tmp_path):
    from datetime import date, timedelta
    from argus_assistant.finance_insights_ui import FinanceInsightsPage
    app = QApplication.instance() or QApplication([])
    ledger = Ledger(tmp_path/"finance.db", Vault())
    a = ledger.add_account("Cash")
    for days in (90,60,35):
        ledger.add_transaction(a,(date.today()-timedelta(days=days)).isoformat(),"Cafe","-10")
    ledger.add_transaction(a,date.today().isoformat(),"Cafe","-80")
    page=FinanceInsightsPage(lambda:ledger)
    try:
        page.refresh()
        assert "GBP 80.00 vs earlier median 10.00" in page.output.toPlainText()
    finally:
        page.close()


def test_cash_flow_insufficient_history(tmp_path):
    from argus_assistant.finance_insights_ui import CashFlowPage
    app=QApplication.instance() or QApplication([])
    ledger=Ledger(tmp_path/"finance.db",Vault())
    ledger.add_account("Cash","GBP","10")
    page=CashFlowPage(lambda:ledger)
    try:
        page.refresh()
        assert "Recorded balance: 10.00" in page.output.toPlainText()
        assert "Insufficient recorded history" in page.output.toPlainText()
    finally:
        page.close()


def test_net_worth_page(tmp_path):
    from argus_assistant.investments import Portfolio
    from argus_assistant.net_worth_ui import NetWorthPage
    app=QApplication.instance() or QApplication([])
    vault=Vault()
    ledger=Ledger(tmp_path/"finance.db",vault)
    portfolio=Portfolio(tmp_path/"portfolio.db",vault)
    ledger.add_account("Cash","GBP","10")
    portfolio.add("TEST","Stock","GBP","2","10","15")
    page=NetWorthPage(lambda:ledger,lambda:portfolio)
    try:
        page.refresh()
        assert "GBP · recorded known net: 40.00" in page.output.toPlainText()
        assert "No saved valuation snapshots" in page.history.toPlainText()
    finally:
        page.close()


def test_portfolio_risk_scenario(tmp_path):
    from argus_assistant.investments import Portfolio
    from argus_assistant.portfolio_risk_ui import PortfolioRiskPage
    app=QApplication.instance() or QApplication([])
    portfolio=Portfolio(tmp_path/"portfolio.db",Vault())
    portfolio.add("TEST","Stock","GBP","1","10","100")
    page=PortfolioRiskPage(lambda:portfolio)
    try:
        page.inputs["Stock"].setValue(-10)
        page.refresh()
        assert "Hypothetical value 90.00" in page.output.toPlainText()
        assert "concentration index 1.000" in page.output.toPlainText()
    finally:
        page.close()


def test_public_quote_dialog_requires_external_opt_in_and_explicit_apply(tmp_path,monkeypatch):
    from datetime import datetime,timezone
    from decimal import Decimal
    from argus_assistant.config import Config
    from argus_assistant.runtime import Runtime
    from argus_assistant.investments import Portfolio
    from argus_assistant.market_quotes import Quote
    from argus_assistant import market_quote_ui
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    portfolio=Portfolio(tmp_path/"portfolio.db",Vault())
    ident=portfolio.add("BTC","Crypto","GBP","2","10","20")
    holding=portfolio.holdings()[0]
    calls=[]
    def fetch(self,symbol,currency,*,approved=False):
        assert approved and (symbol,currency)==("BTC","GBP")
        calls.append(symbol)
        now=datetime.now(timezone.utc)
        return Quote(symbol,currency,Decimal("25.5"),now,now)
    monkeypatch.setattr(market_quote_ui.MarketClient,"fetch",fetch)
    page=market_quote_ui.MarketQuoteDialog(runtime,portfolio,holding)
    try:
        page.fetch()
        assert calls==[] and page.future is None
        runtime.config.set_external_allowed(True)
        page.fetch()
        page.future.result(timeout=5)
        page.poll()
        assert page.apply_button.isEnabled()
        assert portfolio.holdings()[0]["price"]=="20"
        page.apply()
        assert portfolio.holdings()[0]["id"]==ident
        assert portfolio.holdings()[0]["price"]=="25.5"
        assert portfolio.holdings()[0]["source"]=="Coinbase Exchange"
    finally:
        page.timer.stop()
        page.close()
        runtime.close()


def test_public_hourly_prices_export_without_changing_holding(tmp_path,monkeypatch):
    from argus_assistant.config import Config
    from argus_assistant.runtime import Runtime
    from argus_assistant.investments import Portfolio
    from argus_assistant.research_alignment import load_prices
    from argus_assistant import market_quote_ui
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    portfolio=Portfolio(tmp_path/"portfolio.db",Vault())
    portfolio.add("BTC","Crypto","GBP","1","10","20")
    rows=[{"timestamp":"2026-12-26T10:00:00+00:00","price":"50","period_start":"2026-12-26T09:00:00+00:00","source":"Coinbase Exchange","pair":"BTC-GBP"}]
    output=tmp_path/"prices.csv"
    monkeypatch.setattr(market_quote_ui,"fetch_hourly_history",lambda *args,**kwargs:rows)
    monkeypatch.setattr(market_quote_ui.QFileDialog,"getSaveFileName",lambda *args:(str(output),"CSV"))
    page=market_quote_ui.MarketQuoteDialog(runtime,portfolio,portfolio.holdings()[0])
    try:
        page.fetch_history()
        assert page.history_future is None
        runtime.config.set_external_allowed(True)
        page.fetch_history()
        page.history_future.result(timeout=5)
        page.poll()
        assert page.export_button.isEnabled()
        page.export_history()
        assert load_prices(output)[0][1]==50
        assert portfolio.holdings()[0]["price"]=="20"
        page.export_history()
        assert "already exists" in page.status.text()
    finally:
        page.timer.stop()
        page.close()
        runtime.close()

def test_overview_separates_currencies_and_clears_missing_data(tmp_path):
    from datetime import date
    ledger=Ledger(tmp_path/"finance.db",Vault())
    gbp=ledger.add_account("UK","GBP","100")
    ledger.add_account("US","USD","200")
    ledger.add_transaction(gbp,date.today().isoformat(),"Food","-8")
    page=FinancePage(None,ledger)
    try:
        page.refresh()
        assert [v.text() for v in page.overview.values]==["GBP 92.00","GBP 0.00","GBP 8.00","GBP -8.00"]
        page.overview.currency.setCurrentText("USD")
        assert page.overview.values[0].text()=="USD 200.00"
        page.overview.clear()
        assert all(v.text()=="—" for v in page.overview.values)
    finally:page.close()


def test_statement_comparison_requires_review_and_clears_stale_output(tmp_path):
    from PySide6.QtCore import QDate
    from argus_assistant.reconciliation_ui import ReconciliationDialog
    ledger=Ledger(tmp_path/'finance.db',Vault())
    account=ledger.add_account('Cash','GBP','100')
    ledger.add_transaction(account,'2000-01-01','First','-10')
    ledger.add_transaction(account,'2000-01-03','Later','-5')
    dialog=ReconciliationDialog(ledger,account,'GBP')
    try:
        dialog.day.setDate(QDate(2000,1,2))
        dialog.balance.setText('89.50')
        dialog.compare()
        assert 'Confirm account' in dialog.output.toPlainText()
        dialog.review.setChecked(True)
        dialog.compare()
        assert 'GBP -0.50' in dialog.output.toPlainText()
        assert 'Later-dated rows excluded: 1' in dialog.output.toPlainText()
        assert not dialog.review.isChecked()
        dialog.balance.setText('90.00')
        assert not dialog.output.toPlainText()
        assert len(ledger.transactions(account))==2
    finally:dialog.close()
