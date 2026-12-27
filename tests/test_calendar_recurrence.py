import unittest
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
from argus_assistant.calendar_recurrence import expand

class RecurrenceTests(unittest.TestCase):
    def test_weekly_count_and_exdate(self):
        start=datetime(2026,12,28,9,tzinfo=timezone.utc)
        rows=expand(start,{"FREQ":["WEEKLY"],"COUNT":[3]},[start+timedelta(days=7)],start)
        self.assertEqual(rows,[start,start+timedelta(days=14)])

    def test_daily_interval_and_dst_wall_time(self):
        start=datetime(2027,3,27,9,tzinfo=ZoneInfo("Europe/London"))
        rows=expand(start,{"FREQ":["DAILY"],"INTERVAL":[2],"COUNT":[3]},[],start)
        self.assertEqual([v.hour for v in rows],[9,9,9])
        self.assertNotEqual(rows[0].utcoffset(),rows[1].utcoffset())

    def test_unsupported_parameters_and_far_history(self):
        start=datetime(2026,12,28,9,tzinfo=timezone.utc)
        for rule in ({"FREQ":["SECONDLY"]},{"FREQ":["WEEKLY"],"BYMONTH":[1]},{"FREQ":["DAILY"],"COUNT":[0]},{"FREQ":["WEEKLY"],"BYDAY":["TU"]}):
            with self.assertRaises(ValueError):expand(start,rule,[],start)
        with self.assertRaises(ValueError):expand(start,{"FREQ":["DAILY"]},[],start.replace(year=2050))
