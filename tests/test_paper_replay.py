import unittest
from decimal import Decimal
from datetime import datetime,timedelta,timezone
from argus_assistant.paper_replay import PaperReplay

class PaperReplayTests(unittest.TestCase):
    def test_next_observation_accounting_and_rejections(self):
        start=datetime(2026,12,20,tzinfo=timezone.utc)
        prices=[(start+timedelta(hours=i),price) for i,price in enumerate([10,20,30,25])]
        replay=PaperReplay(prices,"100",100)
        replay.queue("Buy","10")
        self.assertEqual(replay.cash,Decimal(100))
        self.assertIn("insufficient",replay.advance().status)
        replay.queue("Buy","2")
        fill=replay.advance()
        self.assertEqual(fill.price,Decimal(30))
        self.assertEqual(replay.cash,Decimal("39.40"))
        self.assertEqual(replay.units,2)
        with self.assertRaises(ValueError):replay.queue("Sell","3")
        replay.queue("Sell","2")
        replay.advance()
        self.assertEqual(replay.valuation()["value"],Decimal("88.90"))
        self.assertEqual(replay.valuation()["benchmark"],Decimal("250"))
        self.assertTrue(replay.finished)
        with self.assertRaises(ValueError):replay.queue("Buy","1")
