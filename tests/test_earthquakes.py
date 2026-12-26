import unittest
import json
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from argus_assistant.earthquakes import EarthquakeClient, parse_feed, PATH
from argus_assistant.osiris import IntelligenceUnavailable


class EarthquakeTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,26,tzinfo=timezone.utc)
        self.data={"type":"FeatureCollection",
                   "metadata":{"count":3,"status":200,"generated":int(self.now.timestamp()*1000)},
                   "features":[{"type":"Feature","id":str(i),"properties":{"mag":mag,"type":kind}}
                               for i,(mag,kind) in enumerate([(3.6,"earthquake"),(4.5,"earthquake"),(4.9,"quarry blast")])]}

    def test_counts_timestamps_and_stale(self):
        rows=parse_feed(self.data,self.now)
        self.assertEqual([r.count for r in rows],[2,1])
        self.assertEqual(rows[0].provider_at,self.now.isoformat())
        self.assertIn("Stale",parse_feed(self.data,self.now+timedelta(minutes=6))[0].quality)
        self.data["metadata"]["count"]=0
        with self.assertRaises(ValueError):parse_feed(self.data,self.now)

    def test_permission_and_transport(self):
        with patch("argus_assistant.earthquakes.http.client.HTTPSConnection") as mock:
            with self.assertRaises(PermissionError):EarthquakeClient().fetch()
            mock.assert_not_called()
            response=mock.return_value.getresponse.return_value
            response.status=200
            response.read.return_value=json.dumps(self.data).encode()
            self.assertEqual(EarthquakeClient().fetch(approved=True)[0].count,2)
            self.assertEqual(mock.return_value.request.call_args.args[:2],("GET",PATH))
            mock.return_value.close.assert_called()
            response.status=503
            with self.assertRaises(IntelligenceUnavailable):EarthquakeClient().fetch(approved=True)

    def test_valid_empty_not_error_and_duplicate_rejected(self):
        original=self.data["features"][0]
        self.data["features"]=[original,original]
        self.data["metadata"]["count"]=2
        with self.assertRaises(ValueError):parse_feed(self.data,self.now)
        self.data["metadata"]["count"]=0
        self.data["features"]=[]
        self.assertEqual([r.count for r in parse_feed(self.data,self.now)],[0,0])
