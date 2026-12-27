import unittest
from datetime import datetime, timezone
from unittest.mock import patch
from argus_assistant.satellite import EarthImage, SatelliteClient, parse_images


class SatelliteTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 27, tzinfo=timezone.utc)
        self.item = {"date": "2026-12-26 13:30:00", "image": "epic_1b_20261226133000"}

    def test_metadata_sorted_attributed_path(self):
        other = {"date": "2026-12-26 12:00:00", "image": "epic_1b_20261226120000"}
        snapshot = parse_images([other, self.item, self.item], self.now)
        self.assertEqual(len(snapshot.images), 2)
        self.assertEqual(snapshot.images[0].path, "/archive/natural/2026/12/26/jpg/epic_1b_20261226133000.jpg")

    def test_invalid_date_and_untrusted_path(self):
        for row in ({**self.item, "image": "../../password"},
                    {**self.item, "image": "epic_1b_20261225133000"},
                    {**self.item, "date": "2027-01-01 00:00:00"}):
            with self.assertRaises(ValueError):
                parse_images([row], self.now)

    def test_approval_fixed_archive_and_invalid_content(self):
        selected = parse_images([self.item], self.now).images[0]
        with patch("argus_assistant.satellite.http.client.HTTPSConnection") as connect:
            with self.assertRaises(PermissionError):
                SatelliteClient().fetch()
            with self.assertRaises(PermissionError):
                SatelliteClient().image(selected)
            connect.assert_not_called()
            response = connect.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = b"\xff\xd8test\xff\xd9"
            self.assertEqual(SatelliteClient().image(selected, approved=True), response.read.return_value)
            connect.assert_called_once_with("epic.gsfc.nasa.gov", timeout=20)
            self.assertEqual(connect.return_value.request.call_args.args[:2], ("GET", selected.path))
            response.read.return_value = b"<html>error</html>"
            with self.assertRaises(ValueError):
                SatelliteClient().image(selected, approved=True)
