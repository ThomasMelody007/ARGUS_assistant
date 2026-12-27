from datetime import datetime,timezone
import unittest
from unittest.mock import patch
from argus_assistant.council_news import CouncilClient, parse_council, TOPIC
from argus_assistant.international_news import InternationalNewsClient
from argus_assistant.briefing import build_briefing

NOW=datetime(2026,12,27,tzinfo=timezone.utc)
LINK="https://www.consilium.europa.eu/en/press/press-releases/2026/12/24/sample/"
def item(link,stamp="Thu, 24 Dec 2026 12:00:00 GMT"):
    return f"<item><title>Sample official release</title><link>{link}</link><pubDate>{stamp}</pubDate><description>Not retained</description></item>"
def feed(*items):
    return ("<rss version='2.0'><channel>"+"".join(items)+"</channel></rss>").encode()

class CouncilTests(unittest.TestCase):
    def test_source_and_omissions(self):
        preview=parse_council(feed(item(LINK),item(LINK),item("https://example.org/story"),
                                   item(LINK+"other/","Mon, 28 Dec 2026 12:00:00 GMT")),NOW)
        self.assertEqual(len(preview.headlines),1)
        self.assertEqual(preview.omitted,3)
        self.assertIn("published",preview.summary(NOW))
        self.assertIn("official statements",preview.summary(NOW))
        self.assertNotIn("Not retained",preview.summary(NOW))
        self.assertIn(LINK,build_briefing(now=NOW,sections={"world_news"},world_news=preview))
    def test_consent_and_source_routing(self):
        with patch("argus_assistant.council_news.http.client.HTTPSConnection") as conn:
            with self.assertRaises(PermissionError):
                CouncilClient().fetch()
            conn.assert_not_called()
        with patch("argus_assistant.international_news.CouncilClient") as client:
            with self.assertRaises(PermissionError):
                InternationalNewsClient().fetch(TOPIC)
            InternationalNewsClient().fetch(TOPIC,approved=True)
            client.return_value.fetch.assert_called_once_with(approved=True)
        with self.assertRaises(ValueError):
            parse_council(b'<!DOCTYPE rss [<!ENTITY x "spam">]><rss/>',NOW)
