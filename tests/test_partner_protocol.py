from datetime import datetime,timezone
from threading import Thread
import unittest
from argus_assistant.partner_protocol import PartnerClient,reference_server,signature
from argus_assistant.integrations import AUTHENTICATED_MODE

class PartnerProtocolTests(unittest.TestCase):
    def test_actual_loopback_hmac_exchange(self):
        key="ab"*32
        server=reference_server(0,"ARGUS System",key,lambda:("2026-12-27T00:00:00+00:00",{"cpu_percent":12,"name":"private"}))
        port=server.server_address[1]
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            client=PartnerClient()
            with self.assertRaises(PermissionError):client.fetch(port,"ARGUS System",key)
            with self.assertRaises(RuntimeError):client.fetch(port,"ARGUS System","cd"*32,True)
            snapshot=client.fetch(port,"ARGUS System",key,True)
            self.assertEqual(snapshot.metrics,{"cpu_percent":12})
            self.assertEqual(snapshot.mode,AUTHENTICATED_MODE)
            with self.assertRaises(ValueError):client.fetch(port,"ARGUS Vision",key,True)
            self.assertNotEqual(signature(bytes.fromhex(key),b"response-v1","a",b"one"),signature(bytes.fromhex(key),b"response-v1","a",b"two"))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)
