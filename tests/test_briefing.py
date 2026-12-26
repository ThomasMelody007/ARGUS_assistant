import unittest
from datetime import datetime, timezone
from argus_assistant.briefing import build_briefing, should_run

class Planner:
    def list(self, kind):
        return [{"when":"2026-12-26T09:00:00+00:00","title":"Lecture"}]
    def due(self, now):
        return [{"title":"Assignment"}]

class BriefingTests(unittest.TestCase):
    def test_content_and_unavailable_sources(self):
        now = datetime(2026,12,26,8,tzinfo=timezone.utc)
        text = build_briefing(Planner(), now=now)
        self.assertIn("Lecture", text)
        self.assertIn("Assignment", text)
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
        class Portfolio:
            def totals(self):
                return {"GBP":{"known_value":Decimal("30"),"known_pnl":Decimal("2"),"unpriced":0}}
        text=build_briefing(ledger=Ledger(),portfolio=Portfolio())
        self.assertIn("Finance · manual records only",text)
        self.assertIn("gross spending 1.00",text)
        self.assertIn("known value 30.00",text)
        self.assertNotIn("known value",build_briefing())
