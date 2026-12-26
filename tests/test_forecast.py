import unittest
from datetime import datetime,timedelta,timezone
from argus_assistant.forecast import Point,evaluate

class ForecastTests(unittest.TestCase):
    def points(self):
        start=datetime(2020,1,1,tzinfo=timezone.utc)
        return [Point(start+timedelta(days=i),float(i%7),100+i*.4) for i in range(60)]
    def test_holdout_future_does_not_change_training(self):
        points=self.points()
        base=evaluate(points)
        points[-1]=Point(points[-1].timestamp,points[-1].feature,200)
        changed=evaluate(points)
        self.assertEqual(base["slope"],changed["slope"])
        self.assertNotEqual(base["mae"],changed["mae"])
        self.assertGreater(base["test_count"],0)
        self.assertEqual(len(base["results"]),base["test_count"])
    def test_reject_unsorted_and_insufficient(self):
        with self.assertRaises(ValueError):
            evaluate(self.points()[:10])
        with self.assertRaises(ValueError):
            evaluate(list(reversed(self.points())))
