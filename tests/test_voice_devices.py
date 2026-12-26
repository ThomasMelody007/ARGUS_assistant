import unittest
from types import SimpleNamespace
from unittest.mock import patch,Mock
from argus_assistant.voice import input_devices


class VoiceDevicesTests(unittest.TestCase):
    def test_only_input_devices_and_format_validation_no_recording(self):
        devices=[{"name":"Output","max_input_channels":0},
                 {"name":"Mic","max_input_channels":2},
                 {"name":"Unsupported","max_input_channels":1}]
        def check(**kwargs):
            if kwargs["device"]==2:
                raise RuntimeError("unsupported")
        mod=SimpleNamespace(query_devices=lambda:devices,default=SimpleNamespace(device=(1,0)),
                            check_input_settings=Mock(side_effect=check),RawInputStream=Mock())
        with patch.dict("sys.modules",{"sounddevice":mod}):
            rows=input_devices()
        self.assertEqual([(r["index"],r["default"],r["supported"]) for r in rows],[(1,True,True),(2,False,False)])
        mod.RawInputStream.assert_not_called()
