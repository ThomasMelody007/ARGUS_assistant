import unittest
from datetime import datetime,timezone,timedelta
from argus_assistant.forecast import Point
from argus_assistant.anomalies import detect

class AnomalyTests(unittest.TestCase):
    def setUp(self):
        self.start=datetime(2026,1,1,tzinfo=timezone.utc)
    def points(self,features):
        return [Point(self.start+timedelta(days=i),x,100+i*.5+(i%3)*.2) for i,x in enumerate(features)]
    def test_shock_detected_without_future_leakage(self):
        features=[float(i%7) for i in range(21)]+[100.0]
        small=self.points(features)
        long=self.points(features+[float(i%7) for i in range(20)])
        early,_,_=detect(small,window=20)
        all_events,_,_=detect(long,window=20)
        event=next(e for e in early if e.metric=="Feature")
        self.assertEqual(event.observed,100)
        self.assertGreater(event.robust_score,3.5)
        self.assertEqual(early,[e for e in all_events if e.timestamp<=small[-1].timestamp.isoformat()])
    def test_flat_history_not_fabricated(self):
        rows=[Point(self.start+timedelta(days=i),1.0,100.0) for i in range(24)]
        events,tested,undefined=detect(rows)
        self.assertEqual(events,[])
        self.assertEqual(tested,0)
        self.assertGreater(undefined,0)
    def test_unsorted_or_bad_settings_rejected(self):
        with self.assertRaises(ValueError):detect(self.points([0]*24)[::-1])
        with self.assertRaises(ValueError):detect(self.points([0]*24),threshold=float("nan"))
