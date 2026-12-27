from pathlib import Path
import tempfile
import unittest
from argus_assistant.finance import Ledger
from argus_assistant.ofx_import import read_ofx,import_statement
from test_finance import Vault

class OfxTests(unittest.TestCase):
    def test_actual_atomic_import_and_currency(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"statement.ofx"
            path.write_text('<?xml version="1.0" encoding="UTF-8"?><OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><CURDEF>GBP</CURDEF><BANKTRANLIST><STMTTRN><DTPOSTED>20261225120000.000[0:GMT]</DTPOSTED><TRNAMT>-10.00</TRNAMT><FITID>private-ID</FITID><NAME>Example</NAME></STMTTRN></BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>')
            statement=read_ofx(path)
            ledger=Ledger(Path(tmp)/"finance.db",Vault())
            account=ledger.add_account("Current")
            other=ledger.add_account("Other","USD")
            with self.assertRaises(PermissionError):import_statement(ledger,account,statement)
            with self.assertRaises(ValueError):import_statement(ledger,other,statement,True)
            self.assertEqual(import_statement(ledger,account,statement,True),(1,0))
            self.assertEqual(import_statement(ledger,account,statement,True),(0,1))
            self.assertEqual(ledger.transactions(account)[0]["date"],"2026-12-25")
            self.assertNotIn("private-ID",repr(ledger.transactions(account)))
            path.write_text('<!DOCTYPE OFX [<!ENTITY foo "bad">]><OFX/>')
            with self.assertRaises(ValueError):read_ofx(path)
