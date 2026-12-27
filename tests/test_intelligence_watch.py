import unittest
from argus_assistant.osiris import Observation
from argus_assistant.intelligence_watch import ObservationWatch
class TestIntelligenceWatch(unittest.TestCase):
    def test_source_new_timestamp_threshold_and_dedup(self):
        def row(count,day,source="source"):
            return Observation("count",count,f"2026-12-{day:02}T00:00:00+00:00",None,source,"reported")
        watch=ObservationWatch(row(100,24),10)
        self.assertIsNone(watch.update([row(500,25,"different")]))
        self.assertIsNone(watch.update([row(120,24)]))
        self.assertIsNone(watch.update([row(103,25)]))
        newer=row(90,26)
        self.assertIn("103 → 90 (-13)",watch.update([newer]))
        self.assertIsNone(watch.update([newer]))
