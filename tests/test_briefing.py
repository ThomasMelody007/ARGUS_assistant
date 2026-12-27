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


class EconomicBriefingTests(unittest.TestCase):
    def test_only_opted_in_stored_release_with_provenance(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from argus_assistant.economic_data import EconomicStore,EconomicPoint
        with TemporaryDirectory() as tmp:
            store=EconomicStore(Path(tmp)/"economics.db")
            store.append([EconomicPoint("CPI","UK CPI annual inflation","2026 NOV","3.0","2026-12-16T00:00:00+00:00","2026-12-27T00:00:00+00:00","https://www.ons.gov.uk/fixture")])
            text=build_briefing(sections={"economics"},economics=store)
            self.assertIn("3.0% (2026 NOV)",text)
            self.assertIn("published 2026-12-16",text)
            self.assertIn("not live or forecasts",text)
            self.assertIn("GDP: no stored ONS release",text)
            self.assertIn("Historical values may be revised",text)
            self.assertNotIn("UK economic intelligence",build_briefing(sections=set(),economics=store))

class BenchmarkBriefingTests(unittest.TestCase):
    def test_explicit_stored_benchmark_summary_and_unavailable(self):
        class History:
            def list(self):
                return [{"saved_at":"2026-01-02T00:00:00+00:00","input_start":"2025-01-01","input_end":"2026-01-01","dataset_sha256":"a"*64,"mae":.02,"zero_return_mae":.03,"observed_coverage":.75,"test_count":10}]
        text=build_briefing(sections={"benchmark"},benchmark=History())
        self.assertIn("2.000 percentage points",text)
        self.assertIn("75.0%",text)
        self.assertIn("not live or a forecast",text)
        self.assertNotIn("benchmark",build_briefing(sections=set(),benchmark=History()))
        class Unavailable:
            def list(self):raise RuntimeError("missing key")
        self.assertIn("Encrypted benchmark history unavailable",build_briefing(sections={"benchmark"},benchmark=Unavailable()))

class ActualLocalBriefingTests(unittest.TestCase):
    def test_encrypted_calendar_timetable_and_weather_freshness(self):
        from datetime import date,timedelta
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from argus_assistant.planner import Planner
        from argus_assistant.timetable import Timetable
        from argus_assistant.weather import Weather
        from test_goals import Vault
        now=datetime(2026,12,28,9,tzinfo=timezone.utc)
        with TemporaryDirectory() as d:
            root=Path(d);vault=Vault()
            planner=Planner(root/"planner.db",vault)
            table=Timetable(root/"timetable.db",vault)
            planner.add("event","Local appointment",now+timedelta(hours=1))
            planner.add_all_day("All day event",date(2026,12,28))
            table.add("Monday lecture",now.weekday(),"09:00","10:00")
            table.add("Other day",1,"11:00","12:00")
            weather=Weather(now.isoformat(),5,4,10,0,6,2,20,now.isoformat(),"2026-12-28")
            output=build_briefing(planner,now=now,timetable=table,weather=weather,sections={"planner","timetable","weather"})
            self.assertIn("Local appointment",output)
            self.assertIn("All day — All day event",output)
            self.assertIn("Monday lecture",output)
            self.assertNotIn("Other day",output)
            self.assertIn("UTC forecast day 2026-12-28",output)
            stale=build_briefing(now=now+timedelta(minutes=31),weather=weather,sections={"weather"})
            self.assertIn("forecast expired",stale)
            self.assertNotIn("5 °C",stale)
