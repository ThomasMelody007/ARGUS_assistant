import unittest
from argus_assistant.hardware import Hardware, GPU, GIB
from argus_assistant.model_routing import route_model

class ModelRoutingTests(unittest.TestCase):
    def setUp(self):
        self.hardware=Hardware("test",8,16*GIB,8*GIB,(GPU("test",6144),))
        self.models=[{"name":"qwen2.5:3b-instruct","size":3*GIB},
                     {"name":"smollm2:135m-instruct","size":GIB//4},
                     {"name":"qwen2.5-coder:3b","size":2*GIB},
                     {"name":"llama:70b","size":40*GIB}]
    def test_task_routes(self):
        self.assertEqual(route_model(self.models,self.hardware,"Debug Python code").name,"qwen2.5-coder:3b")
        self.assertEqual(route_model(self.models,self.hardware,"Give a concise answer").name,"smollm2:135m-instruct")
        self.assertEqual(route_model(self.models,self.hardware,"Explain history").name,"qwen2.5:3b-instruct")
    def test_no_unsafe_fallback(self):
        models=[{"name":"llama:cloud","size":1},{"name":"llama:remote","size":1,"remote_host":"remote"},
                {"name":"qwen-embed","size":1},{"name":"llama:70b","size":40*GIB},{"name":"unknown","size":1}]
        self.assertIsNone(route_model(models,self.hardware,"hello"))
    def test_fallback_is_labelled(self):
        route=route_model(self.models[:1],self.hardware,"debug code")
        self.assertIn("fallback",route.reason)
