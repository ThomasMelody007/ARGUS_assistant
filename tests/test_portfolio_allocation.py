from decimal import Decimal
from pathlib import Path
import tempfile
import unittest
from argus_assistant.investments import Portfolio
from argus_assistant.portfolio_allocation import allocation_by_kind
from test_goals import Vault


class PortfolioAllocationTests(unittest.TestCase):
    def test_real_recorded_portfolio_currency_separation_and_exclusions(self):
        with tempfile.TemporaryDirectory() as directory:
            portfolio = Portfolio(Path(directory)/"investments.db", Vault())
            portfolio.add("AAA", "Stock", "GBP", "2", "5", "10")
            portfolio.add("BBB", "Stock", "GBP", "1", "5", "5")
            portfolio.add("CCC", "ETF", "GBP", "3", "10", "25")
            portfolio.add("DDD", "Fund", "GBP", "1", "10")
            portfolio.add("EEE", "Crypto", "USD", "1", "1", "0")
            portfolio.add("FFF", "Fund", "EUR", "1", "1")
            groups = {r["currency"]: r for r in allocation_by_kind(portfolio.holdings())}
            gbp = groups["GBP"]
            self.assertEqual(gbp["total"], Decimal(100))
            self.assertEqual(gbp["unpriced"], 1)
            self.assertEqual([r["percent"] for r in gbp["rows"]], [Decimal(25), Decimal(75)])
            self.assertEqual(groups["USD"]["rows"][0]["value"], Decimal(0))
            self.assertIsNone(groups["USD"]["rows"][0]["percent"])
            self.assertEqual(groups["EUR"]["unpriced"], 1)
            self.assertEqual(groups["EUR"]["rows"], [])
            self.assertEqual(len(portfolio.holdings()), 6)

    def test_empty_and_invalid_input(self):
        self.assertEqual(allocation_by_kind([]), [])
        for value in (Decimal("-1"), Decimal("NaN"), 1):
            with self.assertRaises(ValueError):
                allocation_by_kind([{"currency":"GBP","kind":"Stock","value":value}])
