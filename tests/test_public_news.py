import unittest
from datetime import datetime,timezone,timedelta
from argus_assistant.public_news import parse_news,NewsClient

class NewsTests(unittest.TestCase):
    def test_metadata_and_freshness(self):
        now=datetime(2026,12,27,tzinfo=timezone.utc)
        item={"title":"Example announcement","link":"/government/news/example","public_timestamp":"2026-12-26T00:00:00Z","content_store_document_type":"press_release"}
        preview=parse_news({"results":[item],"total":9},"Technology",now)
        self.assertIn("Example announcement",preview.summary(now))
        self.assertIn("https://www.gov.uk/government/news/example",preview.summary(now))
        self.assertIn("expired",preview.summary(now+timedelta(hours=2)))
        with self.assertRaises(ValueError):parse_news({"results":[{**item,"link":"//example.org"}],"total":1},"Technology",now)
        with self.assertRaises(PermissionError):NewsClient().fetch("Technology")
        with self.assertRaises(ValueError):parse_news({"results":[{**item,"public_timestamp":"2026-12-28T00:00:00Z"}],"total":1},"Technology",now)
