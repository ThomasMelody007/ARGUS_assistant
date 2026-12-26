import unittest
from argus_assistant.system_monitor import Sampler

class SystemTests(unittest.TestCase):
    def test_real_sample(self):
        sampler = Sampler()
        sample = sampler.sample()
        self.assertGreater(sample.memory_total, 0)
        self.assertGreaterEqual(sample.disk_free, 0)
        self.assertTrue(0 <= sample.cpu_percent <= 100)
        second = sampler.sample()
        if second.sent_per_second is not None:
            self.assertGreaterEqual(second.sent_per_second, 0)
            self.assertGreaterEqual(second.received_per_second, 0)
