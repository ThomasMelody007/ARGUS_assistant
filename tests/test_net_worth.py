import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from argus_assistant.finance import Ledger
from argus_assistant.investments import Portfolio
from argus_assistant.net_worth import recorded_net_worth, save_snapshot, snapshots
from test_finance import Vault


class NetWorthTests(unittest.TestCase):
    def test_combined_currency_balances_and_priced_holdings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            vault=Vault()
            ledger=Ledger(root/"finance.db",vault)
            portfolio=Portfolio(root/"portfolio.db",vault)
            a=ledger.add_account("Cash","GBP","500")
            ledger.add_account("Credit","GBP","-50")
            ledger.add_transaction(a,"2026-12-10","Food","-20")
            ledger.add_transaction(a,"2026-12-30","Future","100")
            portfolio.add("TEST","Stock","GBP","2","10","15")
            portfolio.add("UNKNOWN","ETF","GBP","1","20")
            portfolio.add("DOLLAR","Fund","USD","1","30","40")
            rows={r["currency"]:r for r in recorded_net_worth(ledger,portfolio,date(2026,12,26))}
            self.assertEqual(rows["GBP"]["known_net"],Decimal("460"))
            self.assertEqual(rows["GBP"]["future"],1)
            self.assertEqual(rows["GBP"]["unpriced"],1)
            self.assertEqual(rows["USD"]["known_net"],Decimal("40"))
            self.assertEqual(snapshots(ledger),[])
            ident=save_snapshot(ledger,portfolio)
            self.assertEqual(snapshots(ledger)[0]["id"],ident)
            self.assertNotIn(b"net-worth-snapshot",(root/"finance.db").read_bytes())
            self.assertEqual(len(snapshots(ledger)),1)

    def test_empty_snapshot_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);vault=Vault()
            ledger=Ledger(root/"finance.db",vault)
            portfolio=Portfolio(root/"portfolio.db",vault)
            self.assertEqual(recorded_net_worth(ledger,portfolio),[])
            with self.assertRaises(ValueError):save_snapshot(ledger,portfolio)
