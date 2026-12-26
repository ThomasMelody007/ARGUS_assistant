import tempfile
import unittest
from pathlib import Path
from argus_assistant.osiris import Osiris, ObservationStore

class Fixture(Osiris):
    def _get(self,endpoint):
        if endpoint == "/api/stats":
            return {"stats":{"flights":42,"weather":3,"incidents":None,"sats":False},"timestamp":"2020-01-01T00:00:00Z"}
        if endpoint == "/api/flights":
            return {"commercial_flights":[{"id":"not-stored"},{"id":"also-not-stored"}]}
        return {"total_ships":8,"total_ports":4}

class OsirisTests(unittest.TestCase):
    def test_aggregate_counts_and_storage(self):
        api = Fixture()
        observations = api.stats()+api.commercial()+api.maritime()
        self.assertEqual([x.count for x in observations],[42,3,2,8,4])
        self.assertIn("Stale",observations[0].quality)
        self.assertIn("unavailable",observations[2].quality)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"intel.db"
            store = ObservationStore(path)
            store.append(observations)
            self.assertEqual(store.history("Commercial aircraft")[0].count,2)
            self.assertNotIn(b"not-stored",path.read_bytes())
    def test_origin_restrictions(self):
        for bad in ["http://example.com","https://osirisai.live@example.com","http://127.0.0.1:3000/api"]:
            with self.assertRaises(ValueError):
                Osiris(bad)
        self.assertEqual(Osiris("http://localhost:3000").origin,"http://127.0.0.1:3000")

    def test_history_keeps_sources_distinct(self):
        from argus_assistant.osiris import Observation
        with tempfile.TemporaryDirectory() as tmp:
            store=ObservationStore(Path(tmp)/"intel.db")
            store.append([Observation("Count",1,"2026-12-25T00:00:00+00:00",None,"A","reported"),
                          Observation("Count",2,"2026-12-26T00:00:00+00:00",None,"B","reported"),
                          Observation("Count",3,"2026-12-26T00:00:00+00:00",None,"A","reported")])
            self.assertEqual([r.count for r in store.history("Count",source="A")],[3,1])
            self.assertEqual([r.count for r in store.history("Count",source="B")],[2])
            self.assertEqual({r.source:r.count for r in store.latest()},{"A":3,"B":2})

    def test_loopback_http_transport_and_unavailable_feed(self):
        import json
        from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
        from threading import Thread
        from argus_assistant.osiris import IntelligenceUnavailable
        received=[]
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                received.append((self.path,self.headers.get("Authorization")))
                if self.path=="/api/stats":
                    body=json.dumps({"stats":{"flights":5},"timestamp":"2026-12-26T12:00:00Z"}).encode()
                    self.send_response(200)
                elif self.path=="/api/flights":
                    body=b"not-json"
                    self.send_response(200)
                else:
                    body=b"{}"
                    self.send_response(503)
                self.send_header("Content-Type","application/json")
                self.send_header("Content-Length",str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            def log_message(self,*args):
                pass
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            client=Osiris(f"http://localhost:{server.server_port}")
            self.assertEqual(client.stats()[0].count,5)
            with self.assertRaises(IntelligenceUnavailable):client.commercial()
            with self.assertRaises(IntelligenceUnavailable):client.maritime()
            self.assertEqual(received,[("/api/stats",None),("/api/flights",None),("/api/maritime",None)])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)
