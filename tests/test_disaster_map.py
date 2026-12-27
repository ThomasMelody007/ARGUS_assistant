import unittest
from argus_assistant.disaster_map import parse_hazard_map

class HazardMapTests(unittest.TestCase):
    def test_points_unique_max_alert_and_missing(self):
        def row(kind,ident,alert,coords):
            return {"properties":{"eventtype":kind,"eventid":ident,"alertlevel":alert,"eventname":"Fixture"},"geometry":{"type":"Point","coordinates":coords}}
        result=parse_hazard_map({"type":"FeatureCollection","features":[row("FL",1,"green",[1,2]),row("FL",1,"red",[3,4]),row("TC",2,"orange",[999,0]),row("WF",3,"green",[10,11])]})
        self.assertEqual((result.reported,result.omitted,len(result.events)),(3,1,2))
        self.assertEqual(result.events[0].alert,"red")
        self.assertEqual(result.events[0].longitude,3)
