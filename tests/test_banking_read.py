import json,unittest
from decimal import Decimal
from unittest.mock import patch
from argus_assistant.banking_read import BankBalanceClient,BankUnavailable,parse_balance

class TestBankingRead(unittest.TestCase):
    def test_minor_units_missing_and_unsupported_currency(self):
        row=parse_balance({"currency":"GBP","current_balance_in_minor":-1234},"sandbox")
        self.assertEqual(row.current,Decimal("-12.34"))
        self.assertIsNone(row.available)
        with self.assertRaises(ValueError):parse_balance({"currency":"JPY","current_balance_in_minor":1234},"sandbox")
        with self.assertRaises(ValueError):parse_balance({"currency":"GBP","current_balance_in_minor":True},"sandbox")

    def test_read_only_bounded_approved_transport(self):
        with patch("argus_assistant.banking_read.http.client.HTTPSConnection") as conn:
            client=BankBalanceClient()
            with self.assertRaises(PermissionError):client.fetch("sandbox","fixture-token","conn","acct")
            conn.assert_not_called()
            with self.assertRaises(ValueError):client.fetch("sandbox","fixture-token","conn","../payout",approved=True)
            conn.assert_not_called()
            response=conn.return_value.getresponse.return_value
            response.status=200
            response.read.return_value=json.dumps({"currency":"GBP","current_balance_in_minor":1250,"available_balance_in_minor":1500}).encode()
            row=client.fetch("sandbox","fixture-token","conn","acct",approved=True)
            self.assertEqual(row.current,Decimal("12.5"))
            conn.assert_called_once_with("api.truelayer-sandbox.com",timeout=15)
            self.assertEqual(conn.return_value.request.call_args.args,("GET","/v3/connected-accounts/acct/balance"))
            response.status=401
            with self.assertRaises(BankUnavailable):client.fetch("sandbox","fixture-token","conn","acct",approved=True)
