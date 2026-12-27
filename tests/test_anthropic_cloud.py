import json
import unittest
from threading import Event
from argus_assistant.anthropic_cloud import AnthropicProvider,VERSION,CloudRefusal
from argus_assistant.ai import ProviderError,Cancelled
from test_cloud import Connection


def sse(*events):
    return b"".join(b"data: "+json.dumps(event).encode()+b"\n\n" for event in events)


def text(value):
    return {"type":"content_block_delta","delta":{"type":"text_delta","text":value}}


def delta(reason):
    return {"type":"message_delta","delta":{"stop_reason":reason}}


class AnthropicCloudTests(unittest.TestCase):
    def test_only_confirmed_prompt_and_text_no_tools(self):
        c=Connection(sse(text("hello"),{"type":"content_block_delta","delta":{"type":"thinking_delta","thinking":"hidden"}},
                         delta("end_turn"),{"type":"message_stop"}))
        p=AnthropicProvider("test-key","fixture-model");p._connection=lambda:c
        with self.assertRaises(PermissionError):list(p.stream("test"))
        self.assertIsNone(c.requested)
        self.assertEqual(list(p.stream("test",True)),["hello"])
        args,kw=c.requested
        self.assertEqual(args,("POST","/v1/messages"))
        self.assertEqual(json.loads(kw["body"]),{"model":"fixture-model","messages":[{"role":"user","content":"test"}],"max_tokens":1024,"stream":True})
        self.assertEqual(kw["headers"]["anthropic-version"],VERSION)
        self.assertEqual(kw["headers"]["Authorization"],"Bearer test-key")
        self.assertTrue(c.closed)

    def test_failure_refusal_and_truncation(self):
        for events,expected in [
            ((text("partial"),),ProviderError),
            ((delta("max_tokens"),{"type":"message_stop"}),ProviderError),
            ((delta("refusal"),{"type":"message_stop"}),CloudRefusal),
            (({"type":"error"},),ProviderError),
            (({"type":"message_stop"},),ProviderError),
        ]:
            c=Connection(sse(*events));p=AnthropicProvider("key","model");p._connection=lambda:c
            with self.assertRaises(expected):list(p.stream("test",True))
            self.assertTrue(c.closed)
        p=AnthropicProvider("key","model")
        cancel=Event();cancel.set()
        with self.assertRaises(Cancelled):list(p.stream("test",True,cancel))
