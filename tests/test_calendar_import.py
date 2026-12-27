import tempfile,unittest
from datetime import datetime,timezone
from pathlib import Path
from argus_assistant.planner import Planner
from argus_assistant.calendar_import import import_ics

class Vault:
    def __init__(self):self.keys={}
    def get(self,key):return self.keys.get(key)
    def store(self,key,value):self.keys[key]=value

FIXTURE="""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//ARGUS fixture//EN
BEGIN:VEVENT
UID:one@example.com
DTSTART:20261226T090000Z
DTEND:20261226T100000Z
SUMMARY:Timed meeting
END:VEVENT
BEGIN:VEVENT
UID:two@example.com
DTSTART:20261226T090000
SUMMARY:Floating time
END:VEVENT
BEGIN:VEVENT
UID:three@example.com
DTSTART:20261226T090000Z
RRULE:FREQ=MONTHLY;BYDAY=1MO
SUMMARY:Recurring
END:VEVENT
END:VCALENDAR
"""

class CalendarImportTests(unittest.TestCase):
    def test_explicit_timed_events_deduplicate_and_skip_unsupported(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            planner=Planner(root/"planner.db",Vault())
            path=root/"calendar.ics"
            path.write_text(FIXTURE,encoding="utf-8")
            self.assertEqual(import_ics(planner,path,datetime(2026,12,27,tzinfo=timezone.utc)),(1,0,2))
            self.assertEqual(import_ics(planner,path,datetime(2026,12,27,tzinfo=timezone.utc)),(0,1,2))
            rows=planner.list("event")
            self.assertEqual(rows[0]["title"],"Timed meeting")
            self.assertEqual(rows[0]["when"],"2026-12-26T09:00:00+00:00")


    def test_weekly_expansion_exdate_and_deduplication(self):
        fixture="""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//ARGUS fixture//EN
BEGIN:VEVENT
UID:weekly@example.com
DTSTART:20261228T090000Z
DTEND:20261228T100000Z
RRULE:FREQ=WEEKLY;COUNT=3
EXDATE:20270104T090000Z
SUMMARY:Weekly meeting
END:VEVENT
END:VCALENDAR
"""
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);planner=Planner(root/"planner.db",Vault())
            path=root/"calendar.ics";path.write_text(fixture)
            now=datetime(2026,12,27,tzinfo=timezone.utc)
            self.assertEqual(import_ics(planner,path,now),(2,0,0))
            self.assertEqual(import_ics(planner,path,now),(0,2,0))
            self.assertEqual([r["when"] for r in planner.list("event")],["2026-12-28T09:00:00+00:00","2027-01-11T09:00:00+00:00"])

    def test_month_end_import_and_deduplication(self):
        fixture="""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//ARGUS fixture//EN
BEGIN:VEVENT
UID:monthend@example.com
DTSTART:20270131T090000Z
RRULE:FREQ=MONTHLY;BYMONTHDAY=-1;COUNT=3
SUMMARY:Month end
END:VEVENT
END:VCALENDAR
"""
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            planner=Planner(root/"planner.db",Vault())
            path=root/"calendar.ics";path.write_text(fixture)
            now=datetime(2027,1,1,tzinfo=timezone.utc)
            self.assertEqual(import_ics(planner,path,now),(3,0,0))
            self.assertEqual(import_ics(planner,path,now),(0,3,0))
            self.assertEqual([r["when"] for r in planner.list("event")],
                             ["2027-01-31T09:00:00+00:00","2027-02-28T09:00:00+00:00","2027-03-31T09:00:00+00:00"])

    def test_all_day_date_range_and_reimport(self):
        fixture="""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//ARGUS fixture//EN
BEGIN:VEVENT
UID:allday@example.com
DTSTART;VALUE=DATE:20270101
DTEND;VALUE=DATE:20270103
SUMMARY:All day fixture
END:VEVENT
BEGIN:VEVENT
UID:recurring-day@example.com
DTSTART;VALUE=DATE:20270101
RRULE:FREQ=MONTHLY;BYDAY=1MO
SUMMARY:Unsupported recurring all day
END:VEVENT
END:VCALENDAR
"""
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            planner=Planner(root/"planner.db",Vault())
            path=root/"calendar.ics";path.write_text(fixture)
            self.assertEqual(import_ics(planner,path),(1,0,1))
            self.assertEqual(import_ics(planner,path),(0,1,1))
            row=planner.list("event")[0]
            self.assertIsNone(row["when"])
            self.assertEqual(row["all_day_start"],"2027-01-01")
            self.assertEqual(row["all_day_end"],"2027-01-03")

    def test_recurring_date_only_ranges_keep_exclusive_end_and_deduplicate(self):
        fixture="""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//ARGUS fixture//EN
BEGIN:VEVENT
UID:recurring-day@example.com
DTSTART;VALUE=DATE:20270101
DTEND;VALUE=DATE:20270103
RRULE:FREQ=WEEKLY;COUNT=3
EXDATE;VALUE=DATE:20270108
SUMMARY:Recurring all day
END:VEVENT
END:VCALENDAR
"""
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);planner=Planner(root/"planner.db",Vault())
            path=root/"calendar.ics";path.write_text(fixture)
            now=datetime(2026,12,27,tzinfo=timezone.utc)
            self.assertEqual(import_ics(planner,path,now),(2,0,0))
            self.assertEqual(import_ics(planner,path,now),(0,2,0))
            rows=sorted(planner.list("event"),key=lambda row:row["all_day_start"])
            self.assertEqual([(r["when"],r["all_day_start"],r["all_day_end"]) for r in rows],
                             [(None,"2027-01-01","2027-01-03"),(None,"2027-01-15","2027-01-17")])

    def test_monthly_ordinal_with_timed_duration(self):
        fixture="""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//ARGUS fixture//EN
BEGIN:VEVENT
UID:firstmon@example.com
DTSTART:20270104T090000Z
DURATION:PT45M
RRULE:FREQ=MONTHLY;BYDAY=1MO;COUNT=2
SUMMARY:First Monday
END:VEVENT
END:VCALENDAR
"""
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);planner=Planner(root/"planner.db",Vault())
            path=root/"calendar.ics";path.write_text(fixture)
            now=datetime(2027,1,1,tzinfo=timezone.utc)
            self.assertEqual(import_ics(planner,path,now),(2,0,0))
            rows=planner.list("event")
            self.assertEqual([r['when'] for r in rows],['2027-01-04T09:00:00+00:00','2027-02-01T09:00:00+00:00'])
            self.assertTrue(all('09:45:00+00:00' in r['notes'] for r in rows))
