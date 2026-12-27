import unittest
from argus_assistant.uk_weather_warnings import parse_warning_feed,official_link,UKWarningClient,LIMIT

class UKWarningsTests(unittest.TestCase):
    def test_direct_link_and_empty_feed_not_all_clear(self):
        raw=b'<rss version="2.0"><channel><title>Met Office warnings</title><item><title>Example warning</title><link>https://weather.metoffice.gov.uk/warnings-and-advice/uk-warnings</link></item></channel></rss>'
        result=parse_warning_feed(raw,"United Kingdom")
        self.assertEqual(result.entries[0].title,"Example warning")
        self.assertTrue(result.entries[0].url.startswith("https://weather.metoffice.gov.uk/"))
        self.assertEqual(parse_warning_feed(b"<rss><channel><title>Met Office warnings</title></channel></rss>","Yorkshire & Humber").entries,())
        with self.assertRaises(PermissionError):UKWarningClient().fetch("United Kingdom")
    def test_reject_untrusted_links_xml_and_limits(self):
        for link in ("https://weather.metoffice.gov.uk.evil.example/a","https://user@weather.metoffice.gov.uk/a","http://weather.metoffice.gov.uk/a","https://weather.metoffice.gov.uk:8080/a"):
            with self.assertRaises(ValueError):official_link(link)
        for raw in (b'<!DOCTYPE rss [<!ENTITY x "unsafe">]><rss/>',b'<html/>',b'x'*(LIMIT+1)):
            with self.assertRaises(ValueError):parse_warning_feed(raw,"United Kingdom")
    def test_bounded_official_redirect_and_rejected_external_redirect(self):
        from unittest.mock import MagicMock,patch
        first=MagicMock(status=301)
        first.getheader.return_value="https://www.metoffice.gov.uk/public/data/PWSCache/WarningsRSS/Region/UK"
        second=MagicMock(status=200)
        second.read.return_value=b"<rss><channel><title>Met Office warnings</title></channel></rss>"
        connections=[MagicMock(),MagicMock()]
        for connection,response in zip(connections,(first,second)):
            connection.getresponse.return_value=response
        with patch("argus_assistant.uk_weather_warnings.http.client.HTTPSConnection",side_effect=connections) as connect:
            self.assertEqual(UKWarningClient().fetch("United Kingdom",True).entries,())
            self.assertEqual(connect.call_count,2)
            self.assertEqual(connect.call_args_list[1].args[0],"www.metoffice.gov.uk")
        first.getheader.return_value="https://untrusted.example/rss"
        with patch("argus_assistant.uk_weather_warnings.http.client.HTTPSConnection",return_value=connections[0]) as connect:
            from argus_assistant.osiris import IntelligenceUnavailable
            with self.assertRaises(IntelligenceUnavailable):UKWarningClient().fetch("United Kingdom",True)
            self.assertEqual(connect.call_count,1)
