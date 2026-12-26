import tempfile
import unittest
from pathlib import Path
from decimal import Decimal
from argus_assistant.finance import Ledger, money

class Vault:
    def __init__(self):
        self.data = {}
    def get(self, key):
        return self.data.get(key)
    def store(self, key, value):
        self.data[key] = value

class FinanceTests(unittest.TestCase):
    def test_exact_money_and_currency_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(Path(tmp)/"finance.db", Vault())
            a = ledger.add_account("Current", "GBP", "100.00")
            b = ledger.add_account("Dollar", "USD", "10")
            ledger.add_transaction(a, "2026-12-01", "Food", "-2.17")
            ledger.add_transaction(b, "2026-12-02", "Income", "11.01")
            balances = {a["currency"]:a["balance"] for a in ledger.balances()}
            self.assertEqual(balances["GBP"], Decimal("97.83"))
            self.assertEqual(balances["USD"], Decimal("21.01"))
            self.assertEqual(ledger.month("2026-12")["GBP"]["spending"], Decimal("2.17"))
            for invalid in ("NaN", "Infinity", "0.001"):
                with self.assertRaises(ValueError):
                    money(invalid)
    def test_import_duplicate_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = Ledger(root/"finance.db", Vault())
            a = ledger.add_account("Current")
            path = root/"bank.csv"
            path.write_text("date,description,amount,id\n2026-12-01,Coffee,-3.25,1\n", encoding="utf-8")
            self.assertEqual(ledger.import_csv(a,path), (1,0))
            self.assertEqual(ledger.import_csv(a,path), (0,1))
            self.assertNotIn(b"Coffee", (root/"finance.db").read_bytes())
