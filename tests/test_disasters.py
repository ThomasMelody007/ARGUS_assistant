import json
import unittest
from unittest.mock import patch
from argus_assistant.disasters import DisasterClient,parse_disasters,PATH
from argus_assistant.osiris import IntelligenceUnavailable


class DisasterTests(unittest.TestCase):
    def example(self):
        def row(kind,ident,level):
            return {"type":"Feature","properties":{"eventtype":kind,"eventid":ident,"alertlevel":level}}
        return {"type":"FeatureCollection","features":[row("FL",1,"green"),row("FL",1,"Orange"),
            row("TC","2","red"),row("WF",3,"green")]}

    def test_counts_are_unique_and_require_valid_schema(self):
        rows={r.metric:r for r in parse_disasters(self.example())}
        self.assertEqual(rows["GDACS Flood events returned"].count,1)
        self.assertEqual(rows["GDACS Tropical cyclone events returned"].count,1)
        self.assertEqual(rows["GDACS orange/red events returned"].count,2)
        self.assertIn("not all hazards",rows["GDACS Flood events returned"].quality)
        self.assertIsNone(rows["GDACS Flood events returned"].provider_at)
        invalid=self.example()
        invalid["features"][0]["properties"]["eventid"]="bad"
        with self.assertRaises(ValueError):parse_disasters(invalid)

    def test_live_transport_permission_and_unavailable(self):
        with patch("argus_assistant.disasters.http.client.HTTPSConnection") as mock:
            with self.assertRaises(PermissionError):DisasterClient().fetch()
            mock.assert_not_called()
            response=mock.return_value.getresponse.return_value
            response.status=200
            response.read.return_value=json.dumps(self.example()).encode()
            self.assertEqual(len(DisasterClient().fetch(approved=True)),7)
            self.assertEqual(mock.return_value.request.call_args.args[:2],("GET",PATH))
            response.status=503
            with self.assertRaises(IntelligenceUnavailable):DisasterClient().fetch(approved=True)
