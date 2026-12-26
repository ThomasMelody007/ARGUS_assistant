import tempfile
import unittest
from pathlib import Path
from datetime import datetime,timezone
from decimal import Decimal
from argus_assistant.osiris import Observation
from argus_assistant.research_alignment import align_prices,load_prices,export_aligned
from argus_assistant.forecast import load_series


class AlignmentTests(unittest.TestCase):
    def test_never_use_future_or_stale_observations(self):
        def obs(at,count,quality="reported",provider=None):
            return Observation("test",count,at,provider or at,"source",quality)
        def at(hour):
            return datetime(2026,12,26,hour,tzinfo=timezone.utc)
        observations=[obs(at(10).isoformat(),100),obs(at(12).isoformat(),120),
                      obs(at(13).isoformat(),999,"Stale or clock mismatch")]
        prices=[(at(h),Decimal(h)) for h in (9,10,11,12,13,14)]
        result=align_prices(prices,observations,max_lag_minutes=60)
        self.assertEqual([r["feature"] for r in result],[100,100,120,120])
        self.assertEqual([r["price"] for r in result],["10","11","12","13"])
        self.assertTrue(all(r["collected_at"]<=r["timestamp"] for r in result))

    def test_import_export_is_bounded_and_non_overwriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/"price.csv"
            source.write_text("timestamp,price\n2026-12-26T10:00:00Z,100.50\n",encoding="utf-8")
            prices=load_prices(source)
            at=prices[0][0].isoformat()
            row=Observation("metric",5,at,at,"source","reported")
            output=root/"aligned.csv"
            export_aligned(output,align_prices(prices,[row]))
            self.assertEqual(load_series(output)[0].feature,5)
            with self.assertRaises(FileExistsError):export_aligned(output,align_prices(prices,[row]))
            source.write_text("timestamp,price\n2026-12-26T10:00:00,100\n",encoding="utf-8")
            with self.assertRaises(ValueError):load_prices(source)
