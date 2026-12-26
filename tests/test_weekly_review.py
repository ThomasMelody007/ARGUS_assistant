import tempfile, unittest, json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from argus_assistant.weekly_review import build_review, should_review, week_key
from argus_assistant.planner import Planner
from argus_assistant.habits import Habits
from argus_assistant.goals import Goals
from test_goals import Vault


class WeeklyTests(unittest.TestCase):
    def test_recorded_date_counts_and_reopened_tasks(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); vault=Vault()
            planner=Planner(root/'planner.db',vault)
            habits=Habits(root/'habits.db',vault)
            goals=Goals(root/'goals.db',vault)
            now=datetime(2026,12,27,19,tzinfo=timezone.utc)
            for days in (1,8):
                ident=planner.add('task',f'Task {days}',now-timedelta(days=days))
                planner.set_done(ident,now=now-timedelta(days=days))
            old=planner.add('task','Reopened',now-timedelta(days=2))
            planner.set_done(old,now=now)
            planner.set_done(old,False,now=now)
            legacy=planner.store.save('Legacy task',json.dumps({'when':None,'notes':'','done':True}),'task')
            planner.set_done(legacy,now=now)
            ident=habits.add('Read')
            habits.toggle(ident,now.date())
            goals.save('Project',progress=30)
            result=build_review(planner,habits,goals,now)
            self.assertIn('Completed with a recorded date in this period: 1',result)
            self.assertIn('Open: 1 · Due: 1',result)
            self.assertIn('without a timestamp: 1',result)
            self.assertIn('Read: 1/7 days',result)
            self.assertIn('Project: 30%',result)

    def test_schedule_once_per_week(self):
        now=datetime(2026,12,27,19,tzinfo=timezone.utc)
        self.assertTrue(should_review(now,''))
        self.assertFalse(should_review(now,week_key(now)))
        self.assertFalse(should_review(now-timedelta(hours=2),''))
        self.assertFalse(should_review(now+timedelta(days=1),''))
