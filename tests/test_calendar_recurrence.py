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

    def test_monthly_skips_nonexistent_day_and_counts_valid_instances(self):
        start=datetime(2027,1,31,9,tzinfo=timezone.utc)
        rows=expand(start,{"FREQ":["MONTHLY"],"COUNT":[3]},[],start,days=180)
        self.assertEqual([(v.month,v.day) for v in rows],[(1,31),(3,31),(5,31)])

    def test_month_end_rule_and_exdate(self):
        start=datetime(2027,1,31,9,tzinfo=timezone.utc)
        excluded=[datetime(2027,2,28,9,tzinfo=timezone.utc)]
        rows=expand(start,{"FREQ":["MONTHLY"],"BYMONTHDAY":[-1],"COUNT":[3]},excluded,start)
        self.assertEqual([(v.month,v.day) for v in rows],[(1,31),(3,31)])
        for rule in ({"FREQ":["DAILY"],"BYMONTHDAY":[31]},{"FREQ":["MONTHLY"],"BYMONTHDAY":[0]},
                     {"FREQ":["MONTHLY"],"BYDAY":["1MO"]},{"FREQ":["MONTHLY"],"BYMONTHDAY":[1]}):
            with self.assertRaises(ValueError):expand(start,rule,[],start)

    def test_yearly_leap_day_not_shifted(self):
        start=datetime(2024,2,29,9,tzinfo=timezone.utc)
        now=datetime(2028,1,1,tzinfo=timezone.utc)
        rows=expand(start,{"FREQ":["YEARLY"],"COUNT":[2]},[],now)
        self.assertEqual(rows,[datetime(2028,2,29,9,tzinfo=timezone.utc)])
        self.assertEqual(expand(start,{"FREQ":["YEARLY"],"COUNT":[1]},[],now),[])

    def test_date_only_until_exdate_and_no_time_zone(self):
        from datetime import date
        from argus_assistant.calendar_recurrence import expand_dates
        start=date(2027,1,1)
        rows=expand_dates(start,{"FREQ":["DAILY"],"UNTIL":[date(2027,1,4)]},[date(2027,1,2)],start)
        self.assertEqual(rows,[start,date(2027,1,3),date(2027,1,4)])
        self.assertTrue(all(type(row) is date for row in rows))
        with self.assertRaises(ValueError):expand_dates(start,{"FREQ":["DAILY"],"UNTIL":[datetime(2027,1,4,tzinfo=timezone.utc)]},[],start)
        with self.assertRaises(ValueError):expand_dates(start,{"FREQ":["DAILY"]},[datetime(2027,1,4,tzinfo=timezone.utc)],start)

    def test_monthly_first_and_last_weekdays_with_count_and_exclusion(self):
        start=datetime(2027,1,4,9,tzinfo=timezone.utc)
        rows=expand(start,{"FREQ":["MONTHLY"],"BYDAY":["1MO","-1FR"],"COUNT":[4]},
                    [datetime(2027,1,29,9,tzinfo=timezone.utc)],start)
        self.assertEqual([(r.month,r.day) for r in rows],[(1,4),(2,1),(2,26)])
        with self.assertRaises(ValueError):expand(start,{"FREQ":["MONTHLY"],"BYDAY":["1MO"],"BYMONTHDAY":[4]},[],start)
