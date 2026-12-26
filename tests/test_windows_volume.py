import sys
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from argus_assistant.windows_volume import read_volume,set_volume,set_mute,VolumeUnavailable

class VolumeTests(unittest.TestCase):
    def setUp(self):
        self.device=SimpleNamespace(id="fixture",FriendlyName="Fixture speakers",volume_percent=25.0,muted=False)

    def test_no_mutation_without_explicit_approval_or_matching_device(self):
        with patch("argus_assistant.windows_volume._with_device",side_effect=lambda callback:callback(self.device)):
            state=read_volume()
            self.assertEqual(state.percent,25)
            with self.assertRaises(PermissionError):set_volume("fixture",40)
            with self.assertRaises(PermissionError):set_mute("fixture",True)
            with self.assertRaises(VolumeUnavailable):set_volume("different",40,True)
            with self.assertRaises(VolumeUnavailable):set_mute("different",True,True)
            for level in (-1,101,float("nan"),True):
                with self.assertRaises(ValueError):set_volume("fixture",level,True)
            self.assertEqual(self.device.volume_percent,25)
            self.assertFalse(self.device.muted)

    def test_approved_endpoint_level_and_mute_are_independent(self):
        with patch("argus_assistant.windows_volume._with_device",side_effect=lambda callback:callback(self.device)):
            self.assertTrue(set_mute("fixture",True,True).muted)
            state=set_volume("fixture",35,True)
            self.assertEqual(state.percent,35)
            self.assertTrue(state.muted)
            self.assertFalse(set_mute("fixture",False,True).muted)

    @unittest.skipUnless(sys.platform=="win32","Windows actual endpoint discovery")
    def test_real_core_audio_read_or_explicit_unavailability(self):
        from pycaw.pycaw import AudioUtilities
        self.assertTrue(callable(AudioUtilities.GetSpeakers))
        try:
            state=read_volume()
        except VolumeUnavailable as exc:
            self.assertTrue(str(exc))
            print("No usable physical endpoint in this Windows environment:",exc)
        else:
            self.assertTrue(state.device_id)
            self.assertTrue(0<=state.percent<=100)
        # Never change volume or unmute a real device during CI.
