import io,json,unittest
from argus_assistant.cloud import OpenAIProvider
from argus_assistant.ai import ProviderError

class Response(io.BytesIO):
    status=200

class Connection:
    def __init__(self,body):
        self.response=Response(body)
        self.requested=None
        self.closed=False
    def request(self,*args,**kwargs):
        self.requested=(args,kwargs)
    def getresponse(self):
        return self.response
    def close(self):
        self.closed=True

class CloudTests(unittest.TestCase):
    def test_explicit_consent_and_complete_stream(self):
        c=Connection(b'data: {"type":"response.output_text.delta","delta":"hello"}\n\ndata: {"type":"response.completed"}\n\n')
        p=OpenAIProvider("test-key","test-model")
        p._connection=lambda:c
        with self.assertRaises(PermissionError):list(p.stream("test"))
        self.assertIsNone(c.requested)
        self.assertEqual(list(p.stream("test",True)),["hello"])
        args,kw=c.requested
        self.assertEqual(args,("POST","/v1/responses"))
        payload=json.loads(kw["body"])
        self.assertFalse(payload["store"])
        self.assertNotIn("tools",payload)
        self.assertEqual(payload["input"],"test")
        self.assertTrue(c.closed)
    def test_truncated_response_is_not_success(self):
        c=Connection(b'data: {"type":"response.output_text.delta","delta":"partial"}\n\n')
        p=OpenAIProvider("test-key","test-model")
        p._connection=lambda:c
        with self.assertRaises(ProviderError):list(p.stream("test",True))
        self.assertTrue(c.closed)
