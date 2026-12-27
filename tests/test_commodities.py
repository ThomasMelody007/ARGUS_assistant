from datetime import datetime,timezone
from decimal import Decimal
from io import BytesIO
import unittest
from unittest.mock import patch
from openpyxl import Workbook
from argus_assistant.commodities import CommodityClient,parse_workbook


def fixture(unit="($/bbl)",duplicate=False):
    book=Workbook()
    sheet=book.active
    sheet.title="Monthly Prices"
    sheet.append(["World Bank fixture"])
    sheet.append(["","Crude oil, Brent","Gold"])
    sheet.append(["",unit,"($/troy oz)"])
    sheet.append(["2025M11",50,1000])
    sheet.append(["2026M10",80,1500])
    sheet.append(["2026M11",100,2000])
    if duplicate:sheet.append(["2026M11",200,2000])
    sheet.append(["2026M12",1000,3000])
    buffer=BytesIO()
    book.save(buffer)
    book.close()
    return buffer.getvalue()


class CommodityTests(unittest.TestCase):
    def setUp(self):self.now=datetime(2026,12,27,tzinfo=timezone.utc)

    def test_period_units_and_real_gap(self):
        data=parse_workbook(fixture(),self.now)
        row=next(row for row in data.series if row.name=="Crude oil, Brent")
        self.assertEqual(row.prices[-1].period,"2026-11")
        self.assertEqual(row.change(1),Decimal(25))
        self.assertEqual(row.change(12),Decimal(100))
        self.assertEqual(row.missing,21)
        self.assertEqual(row.unit,"USD per barrel")
        self.assertFalse(any(row.name=="Crude oil, Brent" for row in parse_workbook(fixture("wrong"),self.now).series))
        with self.assertRaises(ValueError):parse_workbook(fixture(duplicate=True),self.now)

    def test_approval_before_network(self):
        with patch("argus_assistant.commodities.http.client.HTTPSConnection") as network:
            with self.assertRaises(PermissionError):CommodityClient().fetch()
            network.assert_not_called()
