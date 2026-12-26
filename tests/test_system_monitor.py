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

class ReportTests(unittest.TestCase):
    def test_report_missing_gpu_is_not_fake(self):
        from argus_assistant.system_monitor import SystemSample,health_report
        from argus_assistant.hardware import Hardware
        sample=SystemSample(20,50,2**30,2*2**30,30,2**30,None,None)
        text=health_report(sample,Hardware("Test CPU",4,2*2**30,2**30,()))
        self.assertIn("GPU readings unavailable",text)
        self.assertIn("1.00/2.00 GiB",text)
