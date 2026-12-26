import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from argus_assistant.finance import Ledger
from argus_assistant.finance_insights import unusual_spending
from test_finance import Vault


class SpendingReviewTests(unittest.TestCase):
    def test_median_prior_dates_and_account_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger=Ledger(Path(tmp)/"finance.db",Vault())
            a=ledger.add_account("Current")
            b=ledger.add_account("Other","USD")
            for day, amount in [("2026-09-01","-9"),("2026-10-01","-12"),("2026-11-01","-10")]:
                ledger.add_transaction(a,day,"Coffee shop",amount)
            ledger.add_transaction(a,"2026-12-01","COFFEE SHOP","-51")
            ledger.add_transaction(a,"2026-12-02","Coffee shop","-13")
            ledger.add_transaction(a,"2026-12-03","Coffee shop","500")
            ledger.add_transaction(a,"2027-01-01","Coffee shop","-1000")
            ledger.add_transaction(b,"2026-12-01","Coffee shop","-1000")
            rows=unusual_spending(ledger.transactions(),ledger.accounts(),date(2026,12,26))
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]["typical"],Decimal("10"))
            self.assertEqual(rows[0]["amount"],Decimal("51"))
            self.assertEqual(rows[0]["currency"],"GBP")
            self.assertEqual(rows[0]["days"],3)

    def test_same_day_and_duplicate_rows_do_not_create_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger=Ledger(Path(tmp)/"finance.db",Vault())
            a=ledger.add_account("Current")
            for value in ("-5","-5","-6","-7"):
                ledger.add_transaction(a,"2026-12-01","Cafe",value)
            ledger.add_transaction(a,"2026-12-02","Cafe","-100")
            self.assertEqual(unusual_spending(ledger.transactions(),ledger.accounts(),date(2026,12,26)),[])
