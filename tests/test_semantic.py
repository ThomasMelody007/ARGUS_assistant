import unittest
from argus_assistant.semantic import vectors,rank_texts

class Provider:
    def embed(self,model,inputs):
        return [(1.,0.) if ("computer" in t or "CPU" in t) else (0.,1.) for t in inputs]

class SemanticTests(unittest.TestCase):
    def test_cosine_normalisation_and_ranking(self):
        self.assertEqual(vectors({"embeddings":[[3,4]]},1),[(.6,.8)])
        ranked=rank_texts(Provider(),"fixture","computer",["golf","CPU health"],2)
        self.assertEqual(ranked[0][0],1)
        self.assertGreater(ranked[0][1],ranked[1][1])
        for bad in [[],[[0,0]],[[float("nan"),1]],[[True,1]]]:
            with self.assertRaises(ValueError):vectors({"embeddings":bad},1)

class EmbeddingTransportTests(unittest.TestCase):
    def test_local_endpoint_and_remote_model_rejection(self):
        from threading import Thread
        from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
        import json
        from argus_assistant.semantic import LocalEmbeddings
        from argus_assistant.ai import ProviderError
        calls=[]
        class Fixture(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps({"models":[{"name":"fixture-embed","size":100},{"name":"remote:cloud","size":100}]}).encode())
            def do_POST(self):
                calls.append(self.path)
                data=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps({"embeddings":[[1,0] for _ in data["input"]]}).encode())
        server=ThreadingHTTPServer(("127.0.0.1",0),Fixture)
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            provider=LocalEmbeddings(server.server_port,timeout=2)
            self.assertEqual(provider.embed("fixture-embed",["one","two"]),[(1.0,0.0),(1.0,0.0)])
            with self.assertRaises(ProviderError):provider.embed("remote:cloud",["blocked"])
            self.assertEqual(calls,["/api/embed"])
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
