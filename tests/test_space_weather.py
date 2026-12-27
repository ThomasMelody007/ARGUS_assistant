import unittest
from datetime import datetime,timezone
from argus_assistant.space_weather import SpaceWeatherClient,parse_kp

class SpaceWeatherTests(unittest.TestCase):
    def test_decimal_value_order_and_staleness(self):
        now=datetime(2026,1,1,12,tzinfo=timezone.utc)
        rows=[{"time_tag":"2026-01-01T09:00:00","Kp":4.67,"station_count":8},{"time_tag":"2026-01-01T06:00:00","Kp":2.33,"station_count":7}]
        result=parse_kp(rows,now)
        self.assertEqual(result.readings[-1].kp,4.67)
        self.assertEqual(result.readings[-1].period_at,"2026-01-01T09:00:00+00:00")
        self.assertNotIn("Stale",result.quality)
        self.assertIn("Stale",parse_kp(rows,datetime(2026,1,2,tzinfo=timezone.utc)).quality)
    def test_invalid_duplicate_future_or_permission(self):
        row={"time_tag":"2026-01-01T09:00:00","Kp":4.67,"station_count":8}
        now=datetime(2026,1,1,12,tzinfo=timezone.utc)
        for rows in ([row,row],[{**row,"Kp":10}],[{**row,"time_tag":"2026-01-02T09:00:00"}],[{**row,"station_count":False}]):
            with self.assertRaises(ValueError):parse_kp(rows,now)
        with self.assertRaises(PermissionError):SpaceWeatherClient().fetch()
