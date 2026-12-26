import unittest
from datetime import datetime, timezone
from argus_assistant.briefing import build_briefing, should_run

class Planner:
    def list(self, kind):
        return [{"when":"2026-12-26T09:00:00+00:00","title":"Lecture"}]
    def due(self, now):
        return [{"title":"Assignment"}]
    def upcoming(self, now):
        return [{"title":"Essay","when":"2026-12-28T09:00:00+00:00"}]

class BriefingTests(unittest.TestCase):
    def test_content_and_unavailable_sources(self):
        now = datetime(2026,12,26,8,tzinfo=timezone.utc)
        text = build_briefing(Planner(), now=now)
        self.assertIn("Lecture", text)
        self.assertIn("Assignment", text)
        self.assertIn("Essay",text)
        self.assertIn("Not connected", text)
        self.assertIn("Banking", text)
    def test_schedule_only_once_per_day(self):
        now = datetime(2026,12,26,8,tzinfo=timezone.utc)
        self.assertTrue(should_run(now,7,30,""))
        self.assertFalse(should_run(now,8,30,""))
        self.assertFalse(should_run(now,7,30,"2026-12-26"))

class FinanceBriefingTests(unittest.TestCase):
    def test_manual_finance_is_explicitly_included(self):
        from decimal import Decimal
        class Ledger:
            def month(self,month):
                return {"GBP":{"income":Decimal("2"),"spending":Decimal("1")}}
            def balances(self):return [{"name":"Manual account","currency":"GBP","balance":Decimal("10")}]
            def transactions(self):return []
            def accounts(self):return []
        class Portfolio:
            def totals(self):
                return {"GBP":{"known_value":Decimal("30"),"known_pnl":Decimal("2"),"unpriced":0}}
        text=build_briefing(ledger=Ledger(),portfolio=Portfolio())
        self.assertIn("Finance · manual records only",text)
        self.assertIn("gross spending 1.00",text)
        self.assertIn("known value 30.00",text)
        self.assertIn("Manual account: GBP 10.00",text)
        self.assertIn("not confirmed bills",text)
        self.assertNotIn("known value",build_briefing())


class BriefingCustomisationTests(unittest.TestCase):
    def test_disabled_sections_not_accessed(self):
        class NeverRead:
            def __getattr__(self,name):raise AssertionError('Disabled section accessed')
        text=build_briefing(planner=NeverRead(),sampler=NeverRead(),weather=NeverRead(),timetable=NeverRead(),sections=set())
        self.assertIn('Daily briefing',text)
        self.assertNotIn('System:',text)
        self.assertNotIn('Planner:',text)
        self.assertNotIn('Not connected',text)
    def test_compact_limits_and_discloses_extra(self):
        class Many:
            def list(self,kind):return []
            def due(self,now):return [{'title':f'Task {i}'} for i in range(6)]
            def upcoming(self,now):return []
        text=build_briefing(Many(),sections={'planner'},compact=True)
        self.assertIn('Task 2',text)
        self.assertNotIn('Task 3',text)
        self.assertIn('3 more',text)


class IntelligenceBriefingTests(unittest.TestCase):
    def test_latest_stored_data_and_age_no_live_request(self):
        import tempfile
        from pathlib import Path
        from argus_assistant.osiris import ObservationStore, Observation
        with tempfile.TemporaryDirectory() as tmp:
            store=ObservationStore(Path(tmp)/"osiris.db")
            now=datetime(2026,12,26,8,tzinfo=timezone.utc)
            store.append([
                Observation("Reported aircraft",10,"2026-12-25T12:00:00+00:00",None,"source","Timestamp unavailable"),
                Observation("Reported aircraft",11,"2026-12-26T07:00:00+00:00",None,"source","Timestamp unavailable"),
                Observation("USGS earthquakes",2,"2026-12-26T07:58:00+00:00",None,"other","USGS reported"),
            ])
            text=build_briefing(now=now,sections={"intelligence"},intelligence=store)
            self.assertIn("Reported aircraft: 11",text)
            self.assertNotIn("Reported aircraft: 10",text)
            self.assertIn("Stored snapshot >15 min old",text)
            self.assertIn("Recently collected snapshot",text)
            self.assertIn("not live",text)
            self.assertNotIn("Reported aircraft",build_briefing(now=now,sections=set(),intelligence=store))
