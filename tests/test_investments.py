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

class PortfolioTrackingTests(unittest.TestCase):
    def test_currency_allocation_price_history_watch_and_dividends(self):
        with tempfile.TemporaryDirectory() as d:
            p=Portfolio(Path(d)/"portfolio.db",Vault())
            a=p.add("A","Stock","GBP","2","10","20")
            p.add("B","ETF","GBP","1","20","60")
            p.add("C","Stock","USD","1","10","90")
            allocation={r["symbol"]:r["percent"] for r in p.allocation()}
            self.assertEqual(allocation["A"],Decimal("40"))
            self.assertEqual(allocation["C"],Decimal("100"))
            p.update_price(a,"25")
            row=next(r for r in p.holdings() if r["id"]==a)
            self.assertEqual(row["price_history"][0]["price"],"20")
            p.watch("Example","ETF","GBP")
            self.assertEqual(p.watchlist()[0]["symbol"],"EXAMPLE")
            p.record_dividend("A","GBP","2026-12-01","5.25")
            self.assertEqual(p.dividends()[0]["amount"],"5.25")
