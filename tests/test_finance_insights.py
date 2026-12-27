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


class CashFlowTests(unittest.TestCase):
    def test_three_complete_months_excludes_future_and_current_month(self):
        from argus_assistant.finance_insights import cash_flow_projection
        with tempfile.TemporaryDirectory() as tmp:
            ledger=Ledger(Path(tmp)/"finance.db",Vault())
            a=ledger.add_account("Current","GBP","100")
            b=ledger.add_account("Other","USD","20")
            # September-November have 91 days.
            for month in (9,10,11):
                ledger.add_transaction(a,f"2026-{month:02}-01","Income","910")
                ledger.add_transaction(a,f"2026-{month:02}-02","Outflow","-455")
            ledger.add_transaction(a,"2026-12-01","Extra","35")
            ledger.add_transaction(a,"2026-12-27","Future","999")
            ledger.add_transaction(b,"2026-11-01","Other","1")
            rows={r["currency"]:r for r in cash_flow_projection(ledger.transactions(),ledger.accounts(),date(2026,12,26))}
            self.assertEqual(rows["GBP"]["balance"],Decimal("1500"))
            self.assertEqual(rows["GBP"]["income"],Decimal("900"))
            self.assertEqual(rows["GBP"]["spending"],Decimal("450"))
            self.assertEqual(rows["GBP"]["projected"],Decimal("1950"))
            self.assertEqual(rows["GBP"]["future_entries"],1)
            self.assertIsNone(rows["USD"]["projected"])
            self.assertEqual(rows["USD"]["balance"],Decimal("21"))

    def test_year_boundary_and_missing_month(self):
        from argus_assistant.finance_insights import cash_flow_projection
        accounts=[{"id":"a","name":"Cash","currency":"GBP","opening":"0"}]
        rows=[{"account":"a","date":day,"amount":"1"} for day in ("2026-10-01","2026-11-01","2026-12-01")]
        result=cash_flow_projection(rows,accounts,date(2027,1,1))[0]
        self.assertEqual(result["months"],3)
        self.assertEqual(result["income"],Decimal("0.98"))
        self.assertEqual(result["projected"],Decimal("3.98"))
        self.assertIsNone(cash_flow_projection(rows[:-1],accounts,date(2027,1,1))[0]["projected"])

class SpendingAlertTests(unittest.TestCase):
    def test_session_dedup(self):
        from argus_assistant.finance_insights import SpendingAlertTracker
        tracker=SpendingAlertTracker()
        self.assertEqual(tracker.check([{"alert_key":"one"}]),1)
        self.assertEqual(tracker.check([{"alert_key":"one"},{"alert_key":"two"}]),1)
        self.assertEqual(tracker.check([]),0)
        self.assertEqual(tracker.check([{"alert_key":"one"}]),0)
