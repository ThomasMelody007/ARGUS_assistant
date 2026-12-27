from datetime import datetime,timezone,timedelta
from pathlib import Path
import tempfile
import unittest
from argus_assistant.investments import Portfolio
from argus_assistant.portfolio_history import capture_valuation,valuation_history,delete_valuation,series_for_currency
from test_goals import Vault


class PortfolioHistoryTests(unittest.TestCase):
    def test_actual_encrypted_snapshots_are_immutable_and_currency_separated(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"investments.db"
            portfolio=Portfolio(path,Vault())
            stamp=datetime(2026,12,27,12,tzinfo=timezone.utc)
            with self.assertRaises(PermissionError):
                capture_valuation(portfolio)
            with self.assertRaises(ValueError):
                capture_valuation(portfolio,True,stamp)
            ident=portfolio.add("AAA","Stock","GBP","2","10","15")
            portfolio.add("BBB","ETF","GBP","1","20")
            portfolio.add("CCC","Crypto","USD","1","10","5")
            capture_valuation(portfolio,True,stamp)
            portfolio.update_price(ident,"18")
            capture_valuation(portfolio,True,stamp+timedelta(days=1))
            history=valuation_history(portfolio)
            self.assertEqual(len(history),2)
            self.assertEqual([str(value) for _,value in series_for_currency(history,"GBP")],["30","36"])
            self.assertEqual(series_for_currency(history,"EUR"),[])
            self.assertEqual(history[0]["rows"][0]["known_value"],"36")
            self.assertEqual(history[1]["rows"][0]["known_value"],"30")
            self.assertEqual(history[1]["rows"][0]["unrealised_pnl"],"10")
            self.assertEqual(history[1]["rows"][0]["unpriced"],1)
            self.assertEqual(history[1]["rows"][1]["currency"],"USD")
            self.assertEqual(history[1]["rows"][1]["unrealised_pnl"],"-5")
            self.assertNotIn(b"known_value",path.read_bytes())
            self.assertEqual(len(portfolio.holdings()),3)
            with self.assertRaises(PermissionError):
                delete_valuation(portfolio,history[0]["id"])
            self.assertFalse(delete_valuation(portfolio,ident,True))
            self.assertTrue(delete_valuation(portfolio,history[0]["id"],True))
            self.assertEqual(len(valuation_history(portfolio)),1)
            self.assertEqual(len(portfolio.holdings()),3)
