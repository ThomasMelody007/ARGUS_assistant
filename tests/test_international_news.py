import unittest
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from argus_assistant.international_news import InternationalNewsClient,parse_articles,publisher_url
from argus_assistant.briefing import build_briefing


class InternationalNewsTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,27,12,tzinfo=timezone.utc)
        self.row={"title":"Fixture economic policy headline","url":"https://news.publisher.org/article","seendate":"20261227T100000Z","language":"English","sourcecountry":"United Kingdom"}

    def test_safe_links_and_metadata_freshness(self):
        for link in ("file:///etc/passwd","https://127.0.0.1/foo","https://a.local/foo","https://u@publisher.org/a",
                     "https://publisher.org:1234/a","https://publisher.org/<img>","javascript:alert(1)"):
            with self.assertRaises(ValueError):publisher_url(link)
        data={"articles":[self.row,self.row,{**self.row,"url":"https://127.0.0.1/a"},{**self.row,"seendate":"20261228T000000Z"}]}
        preview=parse_articles(data,"Economy and markets",self.now)
        self.assertEqual(len(preview.headlines),1)
        self.assertEqual(preview.omitted,3)
        self.assertIn("indexed",preview.summary(self.now))
        self.assertIn("expired",preview.summary(self.now+timedelta(hours=2)))
        self.assertIn(self.row["url"],build_briefing(now=self.now,sections={"world_news"},world_news=preview))
        self.assertNotIn(self.row["url"],build_briefing(now=self.now,sections=set(),world_news=preview))

    def test_approval_and_fixed_topic(self):
        with patch("argus_assistant.international_news.http.client.HTTPSConnection") as network:
            with self.assertRaises(PermissionError):InternationalNewsClient().fetch("Economy and markets")
            with self.assertRaises(ValueError):InternationalNewsClient().fetch("private query",approved=True)
            network.assert_not_called()
