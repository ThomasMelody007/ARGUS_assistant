import unittest,tempfile
from pathlib import Path
from datetime import datetime,timezone
from unittest.mock import patch
from argus_assistant.economic_data import parse_series,EconomicClient,EconomicStore

class EconomicsTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,27,tzinfo=timezone.utc)
        self.data={"description":{"cdid":"D7G7","unit":"%","releaseDate":"2026-12-16T00:00:00Z"},"months":[{"label":"2026 NOV","value":"3.0"},{"label":"2026 OCT","value":"3.2"},{"label":"2026 SEP","value":"NaN"},{"label":"2027 JAN","value":"999"}]}
    def test_release_period_and_vintage(self):
        rows=parse_series("CPI",self.data,self.now)
        self.assertEqual([r.period for r in rows],["2026 OCT","2026 NOV"])
        self.assertEqual(rows[-1].value,"3.0")
        self.assertEqual(rows[-1].release_at,"2026-12-16T00:00:00+00:00")
        with tempfile.TemporaryDirectory() as d:
            store=EconomicStore(Path(d)/"economics.db")
            store.append(rows);store.append(rows)
            self.assertEqual(len(store.latest_release("CPI")),2)
            self.data["description"]["releaseDate"]="2026-12-24T00:00:00Z"
            self.data["months"][0]["value"]="3.1"
            store.append(parse_series("CPI",self.data,self.now))
            self.assertEqual(store.latest_release("CPI")[0].value,"3.1")
    def test_reject_wrong_identity_and_no_request_without_consent(self):
        self.data["description"]["cdid"]="OTHER"
        with self.assertRaises(ValueError):parse_series("CPI",self.data,self.now)
        with patch("argus_assistant.economic_data.http.client.HTTPSConnection") as connect:
            with self.assertRaises(PermissionError):EconomicClient().fetch("CPI")
            with self.assertRaises(ValueError):EconomicClient().fetch("anything",True)
            connect.assert_not_called()
    def test_quarterly_frequency(self):
        data={"description":{"cdid":"IHYQ","unit":"%","releaseDate":"2026-12-22T00:00:00Z"},"quarters":[{"label":"2026 Q3","value":"0.2"},{"label":"2026 Q2","value":"-0.1"}]}
        self.assertEqual([r.value for r in parse_series("GDP",data,self.now)],["-0.1","0.2"])

    def test_energy_and_labour_series(self):
        energy={"description":{"cdid":"D7GT","unit":"%","releaseDate":"2026-12-16T00:00:00Z"},"months":[{"label":"2026 NOV","value":"1.5"}]}
        labour={"description":{"cdid":"MGSX","unit":"%","releaseDate":"2026-12-15T00:00:00Z"},"quarters":[{"label":"2026 Q3","value":"4.9"}]}
        self.assertEqual(parse_series("ENERGY_CPI",energy,self.now)[0].value,"1.5")
        self.assertEqual(parse_series("UNEMPLOYMENT",labour,self.now)[0].period,"2026 Q3")
        with self.assertRaises(ValueError):parse_series("ENERGY_CPI",labour,self.now)
