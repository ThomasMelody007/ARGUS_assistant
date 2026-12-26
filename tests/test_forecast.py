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

    def test_calibration_never_uses_holdout_outcomes(self):
        points=self.points()
        original=evaluate(points)
        points[-1]=Point(points[-1].timestamp,points[-1].feature,200)
        changed=evaluate(points)
        self.assertEqual(original["error_radius"],changed["error_radius"])
        self.assertEqual(original["train_correlation"],changed["train_correlation"])
        self.assertLess(original["calibration_last_outcome"],original["results"][0]["feature_at"])
        self.assertTrue(0<=changed["observed_coverage"]<=1)
        self.assertEqual(original["results"][0]["low"],changed["results"][0]["low"])
        self.assertTrue(all(r["low"]<=r["prediction"]<=r["high"] for r in original["results"]))

    def test_minimum_size_and_constant_return(self):
        points=self.points()[:31]
        points=[Point(p.timestamp,p.feature,100) for p in points]
        result=evaluate(points)
        self.assertGreaterEqual(result["calibration_count"],4)
        self.assertIsNone(result["train_correlation"])
        self.assertEqual(result["error_radius"],0)
        self.assertEqual(result["observed_coverage"],1)
