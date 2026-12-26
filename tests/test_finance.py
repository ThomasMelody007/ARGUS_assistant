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
    def test_budget_currency_category_and_savings_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger=Ledger(Path(tmp)/"finance.db",Vault())
            gbp=ledger.add_account("GBP","GBP")
            usd=ledger.add_account("USD","USD")
            ledger.add_transaction(gbp,"2026-12-01","Food","-12.35","Groceries")
            ledger.add_transaction(usd,"2026-12-01","Other","-100","Groceries")
            ledger.add_transaction(gbp,"2026-11-30","Old","-8","Groceries")
            ledger.add_transaction(gbp,"2026-12-01","Refund","2","Groceries")
            ident=ledger.set_budget("2026-12","GBP","groceries","50")
            self.assertEqual(ledger.set_budget("2026-12","GBP","Groceries","60"),ident)
            rows=ledger.budget_status("2026-12")
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]["spent"],Decimal("12.35"))
            self.assertEqual(rows[0]["remaining"],Decimal("47.65"))
            goal=ledger.add_goal("Trip","GBP","200","25")
            ledger.update_goal(goal,"120")
            self.assertEqual(ledger.goals()[0]["remaining"],Decimal("80.00"))
            with self.assertRaises(ValueError):ledger.set_budget("2026-12","GBP","Food","-1")
    def test_csv_import_rolls_back_all_on_invalid_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            ledger=Ledger(root/"finance.db",Vault())
            account=ledger.add_account("Current")
            csvfile=root/"bank.csv"
            csvfile.write_text("date,description,amount\n2026-12-01,Valid,-1\n2026-12-01,"+"x"*201+",-2\n",encoding="utf-8")
            with self.assertRaises(ValueError):
                ledger.import_csv(account,csvfile)
            self.assertEqual(ledger.transactions(account),[])

    def test_opt_in_categories_use_only_earlier_consistent_manual_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(Path(tmp)/"finance.db", Vault())
            a = ledger.add_account("Current")
            b = ledger.add_account("Other")
            ledger.add_transaction(a,"2026-12-01","Coffee shop","-3","Food")
            ledger.add_transaction(a,"2026-12-02","COFFEE  SHOP","-4",auto_category=True)
            ledger.add_transaction(a,"2026-12-03","Coffee shop","-5")
            ledger.add_transaction(b,"2026-12-03","Coffee shop","-5",auto_category=True)
            ledger.add_transaction(a,"2026-12-03","Coffee shop","5",auto_category=True)
            ledger.add_transaction(a,"2026-12-04","Coffee shop","-5","Work",auto_category=True)
            ledger.add_transaction(a,"2026-12-05","Coffee shop","-5",auto_category=True)
            rows=ledger.transactions(a)
            self.assertEqual(rows[0]["category"],"Uncategorised")
            self.assertEqual(rows[1]["category"],"Work")
            suggested=[r for r in rows if r.get("auto_category")]
            self.assertEqual(len(suggested),1)
            self.assertEqual(suggested[0]["category"],"Food")
            self.assertEqual(ledger.transactions(b)[0]["category"],"Uncategorised")
            self.assertIsNone(ledger.suggest_category(a,"2026-12-01","Coffee shop","-1"))
            self.assertEqual(ledger.suggest_category(a,"2026-12-03","coffee shop","-1"),"Food")
            self.assertEqual(len([r for r in rows if r["category"]=="Uncategorised"]),3)

    def test_csv_opt_in_preserves_explicit_and_ambiguous_categories(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            ledger=Ledger(root/"finance.db",Vault())
            a=ledger.add_account("Current")
            ledger.add_transaction(a,"2026-12-01","Coffee","-3","Food")
            csvfile=root/"bank.csv"
            csvfile.write_text("date,description,amount,category\n2026-12-02,Coffee,-2,\n2026-12-03,Coffee,-4,Work\n2026-12-03,Other,-2,\n",encoding="utf-8")
            self.assertEqual(ledger.import_csv(a,csvfile,auto_category=True),(3,0))
            self.assertEqual(ledger.import_csv(a,csvfile,auto_category=True),(0,3))
            self.assertEqual([(r["category"],r.get("auto_category",False)) for r in ledger.transactions(a) if r["date"]=="2026-12-02"],[("Food",True)])
            self.assertTrue(any(r["category"]=="Work" and not r.get("auto_category") for r in ledger.transactions(a)))
