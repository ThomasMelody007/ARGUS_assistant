import unittest
from datetime import datetime, timezone
from argus_assistant.earthquake_map import parse_map
from argus_assistant.earthquakes import EarthquakeClient

class MapTests(unittest.TestCase):
    def test_map_filters_and_preserves_reported_total(self):
        now = datetime(2026, 12, 27, tzinfo=timezone.utc)
        stamp = int(now.timestamp()*1000)
        def row(i, mag, coordinates, kind="earthquake"):
            return {"type":"Feature", "id":str(i), "properties":{"mag":mag,"type":kind,"time":stamp,"place":"Test location"},
                    "geometry":{"type":"Point","coordinates":coordinates}}
        features = [row(1, 4.6,[-100,40,12]), row(2,3.2,[181,10,0]),row(3,5,[10,20,1],"quarry blast"),row(4,2.4,[1,2,3])]
        snapshot = parse_map({"type":"FeatureCollection","metadata":{"count":4,"status":200,"generated":stamp},"features":features},now)
        self.assertEqual((snapshot.reported,snapshot.omitted,len(snapshot.events)),(2,1,1))
        self.assertEqual(snapshot.events[0].longitude,-100)
        self.assertEqual(snapshot.events[0].occurred_at,now.isoformat())

    def test_permission(self):
        with self.assertRaises(PermissionError):
            EarthquakeClient().fetch_map()
