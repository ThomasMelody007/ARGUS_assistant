import json
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread, Event
from argus_assistant.ai import Ollama, ProviderError, Cancelled

class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"models":[{"name":"local:3b","size":1000},
            {"name":"remote:cloud","size":1000}, {"name":"other","size":0}]}).encode())
    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert payload["stream"] is True
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"message":{"content":"Hello "},"done":false}\n{"message":{"content":"world"},"done":true}\n')

class AITests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Fixture)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.ai = Ollama(self.server.server_port, timeout=2)
    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
    def test_stream_and_filter(self):
        self.assertEqual(self.ai.models(), ["local:3b"])
        self.assertEqual("".join(self.ai.stream("local:3b", [{"role":"user","content":"Hi"}])), "Hello world")
    def test_cloud_and_cancel(self):
        with self.assertRaises(ProviderError):
            list(self.ai.stream("remote:cloud", [{"role":"user","content":"Hi"}]))
        stop = Event()
        stop.set()
        with self.assertRaises(Cancelled):
            list(self.ai.stream("local:3b", [{"role":"user","content":"Hi"}], stop))
