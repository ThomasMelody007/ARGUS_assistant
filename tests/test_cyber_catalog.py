import unittest
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
import json
from argus_assistant.cyber_catalog import parse_catalog,CyberCatalogClient,PATH
from argus_assistant.osiris import IntelligenceUnavailable


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,26,tzinfo=timezone.utc)
        self.data={"catalogVersion":"test","dateReleased":"2026-12-25T00:00:00Z","count":3,
                   "vulnerabilities":[{"cveID":f"CVE-2026-{i:04}","dateAdded":day} for i,day in enumerate(
                       ["2026-12-19","2026-12-20","2026-12-26"],1000)]}

    def test_count_and_calendar_window(self):
        rows=parse_catalog(self.data,self.now)
        self.assertEqual([r.count for r in rows],[3,2])
        self.assertIn("not attack telemetry",rows[0].quality)
        self.assertIn("Old release",parse_catalog(self.data,self.now+timedelta(days=30))[0].quality)
        self.data["vulnerabilities"][1]=self.data["vulnerabilities"][0]
        with self.assertRaises(ValueError):parse_catalog(self.data,self.now)

    def test_transport_and_permission(self):
        with patch("argus_assistant.cyber_catalog.http.client.HTTPSConnection") as mock:
            with self.assertRaises(PermissionError):CyberCatalogClient().fetch()
            mock.assert_not_called()
            response=mock.return_value.getresponse.return_value
            response.status=200
            response.read.return_value=json.dumps(self.data).encode()
            self.assertEqual(CyberCatalogClient().fetch(approved=True)[0].count,3)
            self.assertEqual(mock.return_value.request.call_args.args[:2],("GET",PATH))
            response.read.return_value=b"{}"
            with self.assertRaises(IntelligenceUnavailable):CyberCatalogClient().fetch(approved=True)
