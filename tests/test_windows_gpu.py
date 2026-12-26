import os
import unittest
from argus_assistant.windows_gpu import Adapter,hardware_adapters,enumerate_adapters
from argus_assistant.hardware import GPU,merge_adapters

class AdapterTests(unittest.TestCase):
    def test_inventory_excludes_software_and_remote(self):
        rows=[Adapter("AMD",0x1002,8*1024**3,12*1024**3,0),
              Adapter("Software",0,0,2**30,2),Adapter("Remote",0,0,2**30,1)]
        self.assertEqual([r.name for r in hardware_adapters(rows)],["AMD"])
    def test_merge_deduplicates_nvidia_but_keeps_amd_and_intel(self):
        rows=[Adapter("NVIDIA GPU",0x10de,6*1024**3,4*1024**3,0),
              Adapter("AMD GPU",0x1002,8*1024**3,8*1024**3,0),
              Adapter("Intel GPU",0x8086,128*1024**2,8*1024**3,0)]
        result=merge_adapters((GPU("NVIDIA GPU",6144,25,55),),rows)
        self.assertEqual(len(result),3)
        self.assertEqual(result[0].temperature_c,55)
        self.assertEqual(result[1].vram_mib,8192)
        self.assertIsNone(result[1].usage_percent)
        self.assertEqual(result[2].vram_mib,128)
        self.assertEqual(result[2].shared_mib,8192)
    @unittest.skipUnless(os.name=="nt","Windows DXGI")
    def test_actual_dxgi_enumeration(self):
        rows=enumerate_adapters()
        self.assertIsInstance(rows,tuple)
        for row in rows:
            self.assertGreaterEqual(row.dedicated_bytes,0)
            self.assertEqual(row.flags&3,0)
