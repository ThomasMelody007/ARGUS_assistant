import unittest
from datetime import datetime,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from argus_assistant.equity_quotes import parse_equity,resolve_symbol,EquityClient
from argus_assistant.investments import Portfolio
from test_memory import Vault

class EquityTests(unittest.TestCase):
    def test_reviewed_close_and_exact_identity(self):
        now=datetime.now(timezone.utc)
        meta={"bestMatches":[{"1. symbol":"ABC","3. type":"Equity","4. region":"United States","8. currency":"USD"}]}
        self.assertEqual(resolve_symbol(meta,"ABC"),("USD","Equity"))
        with self.assertRaises(ValueError):resolve_symbol(meta,"XYZ")
        q=parse_equity({"Global Quote":{"01. symbol":"ABC","05. price":"12.50","07. latest trading day":now.date().isoformat()}},"ABC","USD","Equity",now)
        with TemporaryDirectory() as tmp:
            portfolio=Portfolio(Path(tmp)/"investments.db",Vault())
            ident=portfolio.add("ABC","Stock","USD","2","10")
            with self.assertRaises(PermissionError):portfolio.apply_equity_quote(ident,q)
            portfolio.apply_equity_quote(ident,q,True)
            holding=portfolio.holdings()[0]
            self.assertEqual(str(holding["value"]),"25.00")
            self.assertIsNone(holding["price_at"])
            self.assertEqual(holding["price_date"],now.date().isoformat())
            portfolio.update_price(ident,"14")
            self.assertEqual(portfolio.holdings()[0]["price_history"][0]["at"],now.date().isoformat())
        with self.assertRaises(PermissionError):EquityClient().fetch("ABC","test-key")
