from datetime import datetime,timedelta,timezone
from decimal import Decimal
import unittest
from argus_assistant.historical_risk import assess

class HistoricalRiskTests(unittest.TestCase):
    def test_aligned_weighted_returns_and_gap(self):
        origin=datetime(2026,1,1,tzinfo=timezone.utc)
        a=[(origin+timedelta(days=i),Decimal(100) if i%2==0 else Decimal(80)) for i in range(121)]
        b=[(stamp,Decimal(100)) for stamp,_ in a]
        result=assess([a,b],[50,50])
        self.assertEqual(result.periods,120)
        self.assertAlmostEqual(result.worst,-.1)
        self.assertAlmostEqual(result.lower_tail,-.1)
        self.assertAlmostEqual(result.max_drawdown,.1)
        missing=assess([a,b[:60]+b[61:]],[50,50])
        self.assertEqual(missing.periods,118)
        self.assertIsNone(missing.max_drawdown)
        with self.assertRaises(ValueError):assess([a,b],[50,40])
        with self.assertRaises(ValueError):assess([a[:20],b],[50,50])
