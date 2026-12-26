import tempfile
import unittest
from pathlib import Path
from decimal import Decimal
from argus_assistant.investments import Portfolio, projection

class Vault:
    def __init__(self):
        self.data={}
    def get(self,key):
        return self.data.get(key)
    def store(self,key,value):
        self.data[key]=value

class PortfolioTests(unittest.TestCase):
    def test_manual_valuation_and_missing_prices(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Portfolio(Path(tmp)/"portfolio.db",Vault())
            ident=p.add("ABC","Stock","GBP","2.5","10","12")
            p.add("XYZ","ETF","GBP","1","10")
            p.add("USD","Stock","USD","2","5","6")
            self.assertEqual(p.totals()["GBP"]["known_value"],Decimal("30"))
            self.assertEqual(p.totals()["GBP"]["unpriced"],1)
            self.assertEqual(p.totals()["USD"]["known_pnl"],Decimal("2"))
            p.update_price(ident,"8")
            self.assertEqual(p.totals()["GBP"]["known_pnl"],Decimal("-5"))
    def test_no_growth_scenario(self):
        self.assertEqual(projection("100","20","0",1),Decimal("340.00"))
        with self.assertRaises(ValueError):
            projection(100,20,"NaN",1)
