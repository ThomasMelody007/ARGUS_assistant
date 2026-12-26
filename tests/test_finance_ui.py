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
