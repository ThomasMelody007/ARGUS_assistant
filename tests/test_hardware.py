import unittest
from argus_assistant.hardware import Hardware, GPU, GIB, detect_hardware, parse_nvidia, recommend_size

class HardwareTests(unittest.TestCase):
    def test_csv_and_unavailable_metrics(self):
        gpu, = parse_nvidia("Example GPU, 6144, 25, N/A\n")
        self.assertEqual(gpu.vram_mib, 6144)
        self.assertEqual(gpu.usage_percent, 25)
        self.assertIsNone(gpu.temperature_c)
        self.assertEqual(parse_nvidia("Unknown, N/A, N/A, N/A"), ())

    def test_recommendation(self):
        self.assertIn("3–4B", recommend_size(Hardware("CPU", 8, 16*GIB, 8*GIB, (GPU("GPU", 6144),))))
        self.assertIn("Insufficient", recommend_size(Hardware("CPU", 2, 4*GIB, GIB, ())))

    def test_detect_real_hardware(self):
        hw = detect_hardware()
        self.assertGreater(hw.logical_cores, 0)
        self.assertGreater(hw.ram_bytes, 0)

class InstalledModelTests(unittest.TestCase):
    def test_recommendation_keeps_headroom(self):
        from argus_assistant.hardware import Hardware,GIB,recommend_installed
        hardware=Hardware("fixture",4,16*GIB,8*GIB,())
        models=[{"name":"small","size":2*GIB},{"name":"large","size":6*GIB},{"name":"embedding-model","size":3*GIB},{"name":"all-minilm:22m","size":3*GIB},{"name":"custom","size":3*GIB,"family":"bert"}]
        self.assertEqual(recommend_installed(models,hardware),"small")
        self.assertIsNone(recommend_installed([{"name":"large","size":6*GIB}],hardware))

    def test_free_vram_limits_model_budget_and_route(self):
        from argus_assistant.hardware import recommend_installed,model_memory_budget
        from argus_assistant.model_routing import route_model
        gpu,=parse_nvidia("Busy GPU, 16384, 99, 70, 1024")
        self.assertEqual(gpu.free_mib,1024)
        hardware=Hardware("fixture",4,16*GIB,4*GIB,(gpu,))
        self.assertEqual(model_memory_budget(hardware),2*GIB)
        models=[{"name":"qwen-small","size":GIB},{"name":"qwen-large","size":6*GIB},{"name":"qwen:cloud","size":2*GIB},{"name":"qwen-remote","size":2*GIB,"remote_host":"provider.invalid"}]
        self.assertEqual(recommend_installed(models,hardware),"qwen-small")
        self.assertEqual(route_model(models,hardware,"general question").name,"qwen-small")
        self.assertIsNone(parse_nvidia("GPU, 1024, 101, N/A, 2048")[0].free_mib)
        self.assertIsNone(parse_nvidia("GPU, 1024, 101, N/A, 2048")[0].usage_percent)
