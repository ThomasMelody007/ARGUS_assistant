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

    def test_account_discovery_minimises_data_and_uses_documented_endpoint(self):
        from argus_assistant.banking_read import parse_accounts
        item={"id":"fixture-account","account_type":"savings","customer_segment":"retail","currency":"GBP",
              "account_identifiers":[{"type":"iban","iban":"private-iban"}],"account_holder_names":["Private name"]}
        payload={"items":[item],"pagination":{"next_cursor":"fixture-cursor"}}
        with patch("argus_assistant.banking_read.http.client.HTTPSConnection") as conn:
            client=BankBalanceClient()
            with self.assertRaises(PermissionError):client.accounts("sandbox","fixture-token","conn")
            conn.assert_not_called()
            response=conn.return_value.getresponse.return_value
            response.status=200
            response.read.return_value=json.dumps(payload).encode()
            preview=client.accounts("sandbox","fixture-token","conn",approved=True)
            self.assertEqual(conn.return_value.request.call_args.args,("GET","/v3/connected-accounts?type=account"))
            self.assertEqual(preview.accounts[0].ident,"fixture-account")
            self.assertTrue(preview.potentially_incomplete)
            self.assertNotIn("Private name",repr(preview))
            self.assertNotIn("private-iban",repr(preview))
        for invalid in ({"items":[item,item]}, {"items":[{**item,"id":"../private"}]}, {"items":[{**item,"currency":"JPY"}]}):
            with self.assertRaises(ValueError):
                parse_accounts(invalid,"sandbox")

    def test_transaction_request_status_transport_never_exposes_result(self):
        from argus_assistant.banking_read import BankTransactionRequestClient
        ident='f61c0ec7-0f83-414e-8e5f-aace86e0ed35'
        client=BankTransactionRequestClient()
        with patch('argus_assistant.banking_read.http.client.HTTPSConnection') as conn:
            with self.assertRaises(PermissionError):client.create('sandbox','fixture-token','conn','acct','2025-01-01','2025-01-02')
            with self.assertRaises(ValueError):client.create('sandbox','fixture-token','conn','acct','2025-01-01','2025-05-01',approved=True)
            with self.assertRaises(ValueError):client.status('sandbox','fixture-token','conn','acct','../payments',approved=True)
            conn.assert_not_called()
            response=conn.return_value.getresponse.return_value
            response.status=202
            response.read.return_value=json.dumps({'id':ident,'status':'pending'}).encode()
            row=client.create('sandbox','fixture-token','conn','acct','2025-01-01','2025-01-02',approved=True)
            self.assertEqual(row.status,'pending')
            args=conn.return_value.request.call_args
            self.assertEqual(args.args,('POST','/v3/connected-accounts/acct/transactions/requests'))
            self.assertEqual(json.loads(args.kwargs['body']),{'from':'2025-01-01','to':'2025-01-02','page_size':50})
            response.status=200
            response.read.return_value=json.dumps({'id':ident,'status':'completed','result':{'private':'secret bank data'}}).encode()
            result=client.status('sandbox','fixture-token','conn','acct',ident,approved=True)
            self.assertEqual(result.status,'completed')
            self.assertNotIn('secret bank data',repr(result))
            self.assertEqual(conn.return_value.request.call_args.args,('GET',f'/v3/connected-accounts/acct/transactions/requests/{ident}'))
            response.read.return_value=json.dumps({'id':'200552da-13da-43c5-a9b0-04ee1502ac57','status':'completed','result':{}}).encode()
            with self.assertRaises(BankUnavailable):client.status('sandbox','fixture-token','conn','acct',ident,approved=True)
