from decimal import Decimal
from pathlib import Path
import tempfile
import unittest
from argus_assistant.investments import Portfolio
from argus_assistant.portfolio_exposure import UNKNOWN, exposure
from test_investments import Vault


class ExposureTests(unittest.TestCase):
    def test_tag_persistence_and_separate_priced_coverage(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"portfolio.db"
            vault = Vault()
            p = Portfolio(path, vault)
            a = p.add("A", "Stock", "GBP", "2", "10", "50")
            b = p.add("B", "ETF", "GBP", "1", "10", "50")
            c = p.add("C", "Stock", "GBP", "1", "10")
            d = p.add("D", "Stock", "USD", "1", "10", "70")
            with self.assertRaises(PermissionError):
                p.set_sector(a, "Technology")
            with self.assertRaises(ValueError):
                p.set_sector(b, "Technology", approved=True)
            p.set_sector(a, "Technology", approved=True)
            p.set_sector(c, "Technology", approved=True)
            p.set_sector(d, "Energy", approved=True)
            p.update_price(a, "60")
            p = Portfolio(path, vault)
            result = {r["currency"]:r for r in exposure(p.holdings(), "Technology", "-10")}
            gbp = result["GBP"]
            self.assertEqual(gbp["values"], {"Technology":Decimal(120), UNKNOWN:Decimal(50)})
            self.assertEqual(gbp["hypothetical_change"], Decimal(-12))
            self.assertEqual(gbp["unpriced_selected"], 1)
            self.assertEqual(result["USD"]["hypothetical_change"], Decimal(0))
            self.assertEqual(p.holdings()[0].get("sector"), "Technology")
            p.set_sector(a, None, approved=True)
            self.assertNotIn("sector", next(r for r in p.holdings() if r["id"]==a))
            self.assertEqual(len(p.holdings()), 4)

    def test_reject_invalid_shocks(self):
        for sector, shock in (("Unknown", 5), ("Energy", 101), ("Energy", "NaN"), (None, 10)):
            with self.assertRaises(ValueError):
                exposure([], sector, shock)
