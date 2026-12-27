import unittest
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from argus_assistant.travel import parse_status,TravelClient

class TravelTests(unittest.TestCase):
    def test_provider_fields_and_expiry(self):
        now=datetime(2026,12,27,tzinfo=timezone.utc)
        snapshot=parse_status([{"name":"Central","lineStatuses":[{"statusSeverityDescription":"Minor delays"}]}],"London Underground",now)
        self.assertIn("Minor delays",snapshot.summary(now))
        self.assertIn("expired",snapshot.summary(now+timedelta(minutes=6)))
        roads=parse_status([{"displayName":"A1","statusSeverityDescription":"Moderate"}],"London road corridors",now)
        self.assertIn("A1 · Moderate",roads.summary(now))
        with patch("argus_assistant.travel.http.client.HTTPSConnection") as client:
            with self.assertRaises(PermissionError):TravelClient().fetch("London Underground","fake-key")
            with self.assertRaises(ValueError):TravelClient().fetch("London Underground","",approved=True)
            client.assert_not_called()
