import json
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import patch
from argus_assistant.trade_history import TradeClient, parse_history

NOW = datetime(2026, 12, 27, tzinfo=timezone.utc)
IND = "IS.SHP.GOOD.TU"


def fixture(years, indicator=IND, country="WLD", pages=1):
    return json.dumps([{"pages": pages}, [{
        "countryiso3code": country, "indicator": {"id": indicator},
        "date": str(year), "value": value,
    } for year, value in years]]).encode()


class TradeHistoryTests(unittest.TestCase):
    def test_annual_coverage_and_exact_delta(self):
        series = parse_history(fixture([(2025, None), (2024, 125.5), (2023, 100)]), "WLD", IND, NOW)
        self.assertEqual(series.missing, 8)
        self.assertEqual(series.observations[-1].year, 2024)
        self.assertEqual(series.difference(), Decimal("25.5"))
        gap = parse_history(fixture([(2024, 20), (2022, 10)]), "WLD", IND, NOW)
        self.assertIsNone(gap.difference())

    def test_reject_scope_and_bad_data_before_network(self):
        with patch("argus_assistant.trade_history.http.client.HTTPSConnection") as conn:
            with self.assertRaises(PermissionError):
                TradeClient().fetch("WLD", IND)
            with self.assertRaises(ValueError):
                TradeClient().fetch("WLD", "../private", approved=True)
            conn.assert_not_called()
        for raw in (fixture([(2024, 1)], country="GBR"), fixture([(2026, 1)]),
                    fixture([(2024, 1), (2024, 2)]), fixture([(2024, -1)]),
                    fixture([(2024, 1)], pages=2), fixture([(2024, None)])):
            with self.assertRaises(ValueError):
                parse_history(raw, "WLD", IND, NOW)
