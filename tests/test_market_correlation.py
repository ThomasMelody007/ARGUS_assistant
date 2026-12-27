import unittest
from datetime import datetime,timedelta,timezone
from decimal import Decimal
from argus_assistant.market_correlation import compare_returns,format_correlation

class CorrelationTests(unittest.TestCase):
    def rows(self):
        start=datetime(2020,1,1,tzinfo=timezone.utc)
        prices=[Decimal(100+i+(i%3)) for i in range(30)]
        return [(start+timedelta(hours=i),price) for i,price in enumerate(prices)]
    def test_exact_overlap_and_gap_exclusion(self):
        a=self.rows()
        b=[(t,p*2) for t,p in a if t!=a[10][0]]
        report=compare_returns(a,b)
        self.assertEqual(report.paired_count,27)
        self.assertAlmostEqual(report.correlation,1)
        self.assertEqual(report.excluded_a,2)
        self.assertEqual(report.excluded_b,1)
        self.assertIn("no gap filling",format_correlation(report))
    def test_constant_insufficient_shifted_and_duplicate(self):
        a=self.rows()
        self.assertIsNone(compare_returns(a,[(t,Decimal(100)) for t,_ in a]).correlation)
        self.assertIsNone(compare_returns(a[:5],a[:5]).correlation)
        shifted=[(t+timedelta(minutes=1),p) for t,p in a]
        self.assertEqual(compare_returns(a,shifted).paired_count,0)
        with self.assertRaises(ValueError):compare_returns(a,a+[a[-1]])
