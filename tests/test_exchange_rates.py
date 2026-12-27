import unittest
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import patch
from argus_assistant.exchange_rates import ExchangeRateClient, parse_rates

XML=b"""<gesmes:Envelope xmlns:gesmes="http://www.gesmes.org/xml/2002-08-01" xmlns="http://www.ecb.int/vocabulary/2002-08-01/eurofxref">
<Cube><Cube time="2026-12-23"><Cube currency="GBP" rate="0.8"/><Cube currency="USD" rate="1.2"/></Cube>
<Cube time="2026-12-24"><Cube currency="GBP" rate="0.75"/><Cube currency="USD" rate="1.5"/></Cube></Cube></gesmes:Envelope>"""


class ExchangeTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,27,tzinfo=timezone.utc)

    def test_exact_cross_rate_and_date(self):
        history=parse_rates(XML,self.now)
        day=history.days[0]
        self.assertEqual(day.day,"2026-12-24")
        self.assertEqual(day.convert("100","GBP","USD"),Decimal("200"))
        self.assertEqual(day.cross_rate("USD","EUR"),Decimal(1)/Decimal("1.5"))
        with self.assertRaises(ValueError):day.cross_rate("GBP","JPY")
        with self.assertRaises(ValueError):day.convert("NaN","GBP","USD")

    def test_reject_future_invalid_or_duplicate_rates(self):
        for payload in (XML.replace(b"2026-12-24",b"2026-12-28"),XML.replace(b'currency="USD"',b'currency="GBP"'),
                        XML.replace(b'rate="1.5"',b'rate="0"'),b'<!DOCTYPE foo>'+XML):
            with self.assertRaises(ValueError):
                parse_rates(payload,self.now)

    def test_consent_before_connection(self):
        with patch("argus_assistant.exchange_rates.http.client.HTTPSConnection") as connection:
            with self.assertRaises(PermissionError):
                ExchangeRateClient().fetch()
            connection.assert_not_called()
