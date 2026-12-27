from datetime import date
from decimal import Decimal
from pathlib import Path
import tempfile,unittest
from argus_assistant.finance import Ledger
from argus_assistant.reconciliation import compare_statement
from test_finance import Vault


class ReconciliationTests(unittest.TestCase):
    def test_actual_encrypted_snapshot_comparison_is_read_only(self):
        with tempfile.TemporaryDirectory() as root:
            ledger=Ledger(Path(root)/'ledger.db',Vault())
            account=ledger.add_account('Current','GBP','100')
            other=ledger.add_account('Dollar','USD','200')
            ledger.add_transaction(account,'2026-01-01','first','-10.25')
            ledger.add_transaction(account,'2026-01-02','second','1.25')
            ledger.add_transaction(account,'2026-01-03','later','-4.30')
            ledger.add_transaction(other,'2026-01-01','other','55')
            records=ledger.store.list()
            with self.assertRaises(PermissionError):compare_statement(ledger,account,date(2026,1,2),'GBP','91.00')
            result=compare_statement(ledger,account,date(2026,1,2),'GBP','90.55',approved=True,today=date(2026,1,3))
            self.assertEqual(result.recorded,Decimal('91.00'))
            self.assertEqual(result.difference,Decimal('-0.45'))
            self.assertEqual((result.included,result.excluded_later),(2,1))
            self.assertEqual(ledger.store.list(),records)
            with self.assertRaises(ValueError):compare_statement(ledger,account,date(2026,1,2),'USD','90.55',approved=True,today=date(2026,1,3))
            with self.assertRaises(ValueError):compare_statement(ledger,account,date(2026,1,4),'GBP','90.55',approved=True,today=date(2026,1,3))
