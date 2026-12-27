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
