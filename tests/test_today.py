from datetime import datetime,timezone
from types import SimpleNamespace
import unittest
from argus_assistant.today import today_snapshot

class TestToday(unittest.TestCase):
    def test_recorded_today(self):
        now=datetime(2026,12,27,12,tzinfo=timezone.utc)
        planner=SimpleNamespace(list=lambda:[
            {"kind":"event","title":"All day","when":None,"all_day_start":"2026-12-26","all_day_end":"2026-12-28","done":False},
            {"kind":"event","title":"Tomorrow","when":"2026-12-28T09:00:00+00:00","done":False},
            {"kind":"task","title":"Due","when":"2026-12-27T09:00:00+00:00","done":False},
            {"kind":"task","title":"Done","when":None,"done":True}])
        timetable=SimpleNamespace(list=lambda day:[{"start":"14:00","title":"Lecture"}] if day==6 else [])
        habits=SimpleNamespace(list=lambda day:[{"today":True},{"today":False}])
        summary=today_snapshot(planner,timetable,habits,now)
        self.assertEqual(summary["events"],[("All day","All day"),("14:00","Lecture")])
        self.assertEqual((summary["due"],summary["open"],summary["habits_done"],summary["habits_total"]),(1,1,1,2))
