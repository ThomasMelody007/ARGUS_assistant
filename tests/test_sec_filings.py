import unittest
from datetime import datetime,timezone
from unittest.mock import patch
from argus_assistant.sec_filings import parse_filings,SecClient,cik_id,contact_header

class SecFilingsTests(unittest.TestCase):
    def test_exact_issuer_and_form_filter(self):
        data={"cik":"123","name":"Fixture issuer","filings":{"recent":{"form":["8-K","4","10-K/A"],"filingDate":["2026-12-20","2026-12-19","2026-12-18"],"accessionNumber":["0000000123-26-000001","0000000123-26-000002","0000000123-26-000003"]}}}
        result=parse_filings(data,cik_id("123"),datetime(2026,12,27,tzinfo=timezone.utc))
        self.assertEqual([r.form for r in result.rows],["8-K","10-K/A"])
        self.assertEqual(result.rows[0].url,"https://www.sec.gov/Archives/edgar/data/123/000000012326000001/0000000123-26-000001-index.html")
        with self.assertRaises(ValueError):parse_filings(data,cik_id("124"))
        with self.assertRaises(ValueError):contact_header("a@x.com\r\nInjected: x")
        with patch("argus_assistant.sec_filings.http.client.HTTPSConnection") as connect:
            with self.assertRaises(PermissionError):SecClient().fetch("123","test@example.com")
            connect.assert_not_called()
