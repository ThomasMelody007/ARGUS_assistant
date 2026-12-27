from decimal import Decimal
from PySide6.QtWidgets import QMessageBox
from argus_assistant.banking_read import AccountPreview, ConnectedAccount, BankBalance
from argus_assistant.banking_read_ui import BankingPreviewDialog
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime


def test_discovery_requires_own_consent_and_clears_auth_fields(tmp_path,monkeypatch):
    runtime=Runtime.start(Config(tmp_path))
    calls=[]
    stamp="2026-12-27T00:00:00+00:00"

    class Client:
        def accounts(self,environment,token,connection,approved=False):
            calls.append(("accounts",environment,approved))
            assert token=="fixture-token" and connection=="fixture-connection"
            return AccountPreview(environment,(ConnectedAccount("fixture-id","current","retail","GBP"),),False,stamp)

        def fetch(self,environment,token,connection,account,approved=False):
            calls.append(("balance",environment,approved))
            assert account=="fixture-id"
            return BankBalance(environment,"GBP",Decimal("20"),None,None,stamp)

    dialog=BankingPreviewDialog(runtime,client=Client())
    try:
        runtime.config.set_external_allowed(True)
        dialog.fields[0].setText("fixture-token")
        dialog.fields[1].setText("fixture-connection")
        dialog.collect(mode="accounts")
        assert not calls and dialog.future is None
        dialog.consent.setChecked(True)
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        dialog.collect(mode="accounts")
        dialog.future.result(timeout=5)
        dialog.poll()
        assert calls==[("accounts","sandbox",True)]
        assert all(not field.text() for field in dialog.fields)
        assert not dialog.consent.isChecked()
        dialog.accounts.setCurrentIndex(1)
        assert dialog.fields[2].text()=="fixture-id"
        assert "fixture-id" not in dialog.accounts.currentText()
        dialog.environment.setCurrentIndex(1)
        assert dialog.accounts.count()==1 and all(not field.text() for field in dialog.fields)
        assert not dialog.output.toPlainText()
    finally:
        dialog.close()
        runtime.close()


def test_transaction_status_does_not_reuse_consent_or_credentials(tmp_path,monkeypatch):
    from argus_assistant.banking_read import TransactionRequestStatus
    runtime=Runtime.start(Config(tmp_path))
    calls=[]
    ident='f61c0ec7-0f83-414e-8e5f-aace86e0ed35'
    stamp='2026-12-27T00:00:00+00:00'
    class Client:
        def create(self,env,token,connection,account,start,end,approved=False):
            calls.append(('create',env,approved))
            return TransactionRequestStatus(env,ident,'pending',stamp)
        def status(self,env,token,connection,account,request_id,approved=False):
            calls.append(('status',env,approved,request_id))
            return TransactionRequestStatus(env,ident,'completed',stamp)
    dialog=BankingPreviewDialog(runtime)
    dialog.transaction_client=Client()
    try:
        runtime.config.set_external_allowed(True)
        def fill():
            for field,value in zip(dialog.fields,('fixture-token','fixture-conn','fixture-account')):field.setText(value)
        fill()
        dialog.collect(mode='transaction_create')
        assert dialog.future is None
        dialog.consent.setChecked(True)
        monkeypatch.setattr(QMessageBox,'question',lambda *args:QMessageBox.StandardButton.Yes)
        dialog.collect(mode='transaction_create')
        dialog.future.result(timeout=5)
        dialog.poll()
        assert dialog.request_id.text()==ident
        assert all(not field.text() for field in dialog.fields)
        assert not dialog.consent.isChecked()
        assert 'pending' in dialog.output.toPlainText()
        dialog.last_request=None  # bypass cooldown only in this fixture
        fill()
        dialog.collect(mode='transaction_status')
        assert dialog.future is None
        dialog.consent.setChecked(True)
        dialog.collect(mode='transaction_status')
        dialog.future.result(timeout=5)
        dialog.poll()
        assert calls==[('create','sandbox',True),('status','sandbox',True,ident)]
        assert 'completed' in dialog.output.toPlainText()
        assert ident not in dialog.output.toPlainText()
        dialog.environment.setCurrentIndex(1)
        assert not dialog.request_id.text() and not dialog.output.toPlainText()
    finally:
        dialog.close()
        runtime.close()
