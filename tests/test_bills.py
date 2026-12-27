from datetime import date
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from argus_assistant.finance import Ledger
from argus_assistant.bills import BillBook
from test_memory import Vault

class BillsTests(unittest.TestCase):
    def test_recurrence_and_separation(self):
        with TemporaryDirectory() as tmp:
            ledger=Ledger(Path(tmp)/"finance.db",Vault())
            book=BillBook(ledger)
            account=ledger.add_account("Example")
            with self.assertRaises(PermissionError):book.add("Rent","GBP",100,"2027-01-31","Monthly","Bill")
            ident=book.add("Rent","GBP",100,"2027-01-31","Monthly","Bill",True)
            self.assertEqual(book.upcoming(date(2027,1,28))[0]["id"],ident)
            book.mark_paid(ident,"2027-01-31",True)
            self.assertEqual(book.list()[0]["due"],"2027-02-28")
            book.mark_paid(ident,"2027-02-28",True)
            self.assertEqual(book.list()[0]["due"],"2027-03-31")
            with self.assertRaises(ValueError):book.mark_paid(ident,"2027-02-28",True)
            with self.assertRaises(ValueError):book.remove(account,True)
            self.assertEqual(len(ledger.accounts()),1)
            self.assertEqual(ledger.transactions(),[])
            book.remove(ident,True)
            self.assertEqual(book.list(),[])

    def test_weekly_commitment_advances_across_month(self):
        with TemporaryDirectory() as tmp:
            ledger=Ledger(Path(tmp)/"finance.db",Vault())
            book=BillBook(ledger)
            ident=book.add("Weekly service","GBP",5,"2026-12-29","Weekly","Subscription",True)
            book.mark_paid(ident,"2026-12-29",True)
            self.assertEqual(book.list()[0]["due"],"2027-01-05")
            self.assertEqual(ledger.transactions(),[])
