import unittest
from argus_assistant.web_research import parse_research,PublicResearch
from argus_assistant.ai import ProviderError

class ResearchTests(unittest.TestCase):
    def test_safe_inline_annotation(self):
        result={"status":"completed","output":[{"type":"web_search_call","status":"completed"},{"type":"message","content":[{"type":"output_text","text":"<img> Source", "annotations":[{"type":"url_citation","start_index":6,"end_index":12,"url":"https://example.com"}]}]}]}
        parsed=parse_research(result)
        self.assertIn("&lt;img&gt;",parsed.html_body)
        self.assertIn('<a href="https://example.com">Source</a>',parsed.html_body)
        self.assertEqual(parsed.citations,1)
        result["output"][1]["content"][0]["annotations"][0]["url"]="file:///private"
        with self.assertRaises(ProviderError):parse_research(result)
    def test_requires_approval_before_request(self):
        provider=PublicResearch("fixture-key","fixture-model")
        provider._connection=lambda: self.fail("Unexpected external connection")
        with self.assertRaises(PermissionError):provider.search("query")
