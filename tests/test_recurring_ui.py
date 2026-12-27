from datetime import date,timedelta
from PySide6.QtWidgets import QDialog,QComboBox
from argus_assistant.finance import Ledger
from argus_assistant.bills import BillBook
from argus_assistant.recurring_ui import RecurringPage
from test_memory import Vault


def test_reviewed_recurring_candidate_requires_confirmation(tmp_path,monkeypatch):
    ledger=Ledger(tmp_path/"finance.db",Vault())
    account=ledger.add_account("Recorded account")
    for offset in (23,16,9,2):
        ledger.add_transaction(account,(date.today()-timedelta(days=offset)).isoformat(),"Example weekly service","-5")
    page=RecurringPage(lambda:ledger)
    try:
        page.refresh()
        assert page.rows.count()==1
        assert not BillBook(ledger).list()
        page.rows.setCurrentRow(0)
        monkeypatch.setattr(QDialog,"exec",lambda self:QDialog.DialogCode.Rejected)
        page.review_selected()
        assert not BillBook(ledger).list()
        def approve(dialog):
            for field in dialog.findChildren(QComboBox):
                if field.findText("Subscription")>=0:field.setCurrentText("Subscription")
            return QDialog.DialogCode.Accepted
        monkeypatch.setattr(QDialog,"exec",approve)
        page.review_selected()
        saved=BillBook(ledger).list()
        assert len(saved)==1 and saved[0]["kind"]=="Subscription" and saved[0]["cadence"]=="Weekly"
        assert len(ledger.transactions())==4
    finally:
        page.close()
