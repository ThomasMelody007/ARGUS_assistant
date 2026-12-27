import tempfile
import unittest
from datetime import date,datetime,timezone,timedelta
from pathlib import Path
from argus_assistant.planner import Planner
from argus_assistant.briefing import build_briefing
from argus_assistant.personal_context import planner_context
from test_goals import Vault


class AllDayEventTests(unittest.TestCase):
    def test_dates_are_not_invented_utc_midnight_and_end_is_exclusive(self):
        with tempfile.TemporaryDirectory() as directory:
            planner=Planner(Path(directory)/"planner.db",Vault())
            planner.add_all_day("Private event",date(2027,1,1),date(2027,1,3),notes="PRIVATE NOTES")
            row=planner.list("event")[0]
            self.assertIsNone(row["when"])
            self.assertEqual(row["all_day_start"],"2027-01-01")
            self.assertEqual(row["all_day_end"],"2027-01-03")
            prompt=planner_context(row)
            self.assertIn("calendar_end_date_exclusive",prompt)
            self.assertNotIn("scheduled_utc",prompt)
            self.assertNotIn("PRIVATE NOTES",prompt)
            for zone in (timezone(timedelta(hours=-8)),timezone(timedelta(hours=9))):
                text=build_briefing(planner,now=datetime(2027,1,2,23,tzinfo=zone),sections={"planner"})
                self.assertIn("All day — Private event",text)
                text=build_briefing(planner,now=datetime(2027,1,3,0,tzinfo=zone),sections={"planner"})
                self.assertNotIn("Private event",text)
            with self.assertRaises(ValueError):planner.add_all_day("Bad",date(2027,1,3),date(2027,1,3))
            self.assertEqual(planner.due(),[])
