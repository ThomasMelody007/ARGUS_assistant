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
