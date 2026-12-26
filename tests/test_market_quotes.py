import unittest
import tempfile
import json
from pathlib import Path
from datetime import datetime,timezone,timedelta
from decimal import Decimal
from unittest.mock import patch
from argus_assistant.market_quotes import MarketClient,parse_quote,Quote
from argus_assistant.investments import Portfolio
from test_investments import Vault


class QuoteTests(unittest.TestCase):
    def test_transport_permission_and_price_validation(self):
        with patch("argus_assistant.market_quotes.http.client.HTTPSConnection") as mock:
            with self.assertRaises(PermissionError):MarketClient().fetch("BTC","GBP")
            mock.assert_not_called()
            with self.assertRaises(ValueError):MarketClient().fetch("BTC/../../","GBP",approved=True)
            mock.assert_not_called()
            response=mock.return_value.getresponse.return_value
            response.status=200
            now=datetime.now(timezone.utc)
            response.read.return_value=json.dumps({"price":"100.25","time":now.isoformat()}).encode()
            quote=MarketClient().fetch("BTC","GBP",approved=True)
            self.assertEqual(quote.price,Decimal("100.25"))
            self.assertTrue(quote.fresh())
            self.assertEqual(mock.return_value.request.call_args.args[:2],("GET","/products/BTC-GBP/ticker"))
            response.status=404
            with self.assertRaises(RuntimeError):MarketClient().fetch("BTC","GBP",approved=True)

    def test_explicit_quote_application_and_matching(self):
        with tempfile.TemporaryDirectory() as tmp:
            portfolio=Portfolio(Path(tmp)/"portfolio.db",Vault())
            a=portfolio.add("BTC","Crypto","GBP","2","50","70")
            b=portfolio.add("ETH","Crypto","USD","1","50")
            c=portfolio.add("BTC","Stock","GBP","1","50")
            now=datetime.now(timezone.utc)
            quote=parse_quote({"price":"100.25","time":now.isoformat()},"BTC","GBP",now)
            self.assertEqual(next(h for h in portfolio.holdings() if h["id"]==a)["price"],"70")
            for invalid in (b,c):
                with self.assertRaises(ValueError):portfolio.apply_quote(invalid,quote)
            stale=Quote("BTC","GBP",Decimal("100"),now-timedelta(minutes=15),now)
            with self.assertRaises(ValueError):portfolio.apply_quote(a,stale)
            portfolio.apply_quote(a,quote)
            row=next(h for h in portfolio.holdings() if h["id"]==a)
            self.assertEqual(row["value"],Decimal("200.50"))
            self.assertEqual(row["source"],"Coinbase Exchange")
            self.assertEqual(row["price_history"][0]["source"],"Manual entry")

    def test_completed_candles_use_end_time_preserve_gaps(self):
        from argus_assistant.market_quotes import completed_hourly_prices,export_hourly_prices
        from argus_assistant.research_alignment import load_prices
        start=datetime(2026,12,26,tzinfo=timezone.utc)
        end=start+timedelta(hours=3)
        def row(at,close):return [int(at.timestamp()),1,10,3,close,5]
        rows=completed_hourly_prices([row(end,99),row(start+timedelta(hours=2),8),row(start,4)],start,end)
        self.assertEqual([r["timestamp"] for r in rows],[(start+timedelta(hours=1)).isoformat(),end.isoformat()])
        self.assertEqual([r["price"] for r in rows],["4","8"])
        with self.assertRaises(ValueError):completed_hourly_prices([row(start,4),row(start,5)],start,end)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"prices.csv"
            export_hourly_prices(path,[{**row,"source":"Coinbase Exchange","pair":"BTC-USD"} for row in rows])
            self.assertEqual(load_prices(path)[0][1],Decimal(4))
            with self.assertRaises(FileExistsError):export_hourly_prices(path,[{**row,"source":"Coinbase Exchange","pair":"BTC-USD"} for row in rows])

    def test_hourly_transport_does_not_request_without_approval(self):
        from argus_assistant.market_quotes import fetch_hourly_history
        now=datetime(2026,12,26,10,30,tzinfo=timezone.utc)
        with patch("argus_assistant.market_quotes.http.client.HTTPSConnection") as mock:
            with self.assertRaises(PermissionError):fetch_hourly_history("BTC","USD")
            mock.assert_not_called()
            response=mock.return_value.getresponse.return_value
            response.status=200
            start=now.replace(minute=0)-timedelta(hours=1)
            response.read.return_value=json.dumps([[int(start.timestamp()),1,10,4,5,5]]).encode()
            rows=fetch_hourly_history("BTC","USD",approved=True,now=now)
            self.assertEqual(rows[0]["timestamp"],now.replace(minute=0).isoformat())
            self.assertIn("granularity=3600",mock.return_value.request.call_args.args[1])
