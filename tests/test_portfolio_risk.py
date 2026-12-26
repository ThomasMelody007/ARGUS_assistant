import tempfile
import unittest
from pathlib import Path
from decimal import Decimal
from argus_assistant.investments import Portfolio
from argus_assistant.portfolio_risk import analyse
from test_investments import Vault


class RiskTests(unittest.TestCase):
    def test_group_duplicates_and_keep_currencies_separated(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Portfolio(Path(tmp)/"portfolio.db",Vault())
            p.add("ABC","Stock","GBP","1","10","30")
            p.add("ABC","Stock","GBP","1","10","30")
            p.add("DEF","ETF","GBP","1","10","40")
            p.add("UNPRICED","Crypto","GBP","1","10")
            p.add("XYZ","Fund","USD","1","10","100")
            rows={r["currency"]:r for r in analyse(p.holdings(),{"Stock":-10,"ETF":5,"Fund":10})}
            self.assertEqual(rows["GBP"]["largest"],Decimal(".6"))
            self.assertEqual(rows["GBP"]["hhi"],Decimal(".52"))
            self.assertEqual(rows["GBP"]["unpriced"],1)
            self.assertEqual(rows["GBP"]["scenario"],Decimal("96"))
            self.assertEqual(rows["USD"]["scenario"],Decimal("110"))
            with self.assertRaises(ValueError):analyse(p.holdings(),{"Stock":-101})

    def test_unpriced_only_and_zero_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Portfolio(Path(tmp)/"portfolio.db",Vault())
            p.add("UNPRICED","ETF","GBP","1","10")
            row=analyse(p.holdings())[0]
            self.assertIsNone(row["hhi"])
            self.assertIsNone(row["largest"])
