"""Windows default multimedia endpoint volume. No recording or playback."""
from dataclasses import dataclass
import math
import sys

class VolumeUnavailable(RuntimeError):
    pass

@dataclass(frozen=True)
class VolumeState:
    device_id: str
    name: str
    percent: float
    muted: bool

def _with_device(action):
    if sys.platform!="win32":
        raise VolumeUnavailable("Windows audio controls are unavailable on this platform.")
    try:
        import comtypes
        from pycaw.pycaw import AudioUtilities
        comtypes.CoInitialize()
        try:
            device=AudioUtilities.GetSpeakers()
            if device is None:
                raise VolumeUnavailable("No default Windows audio output was found.")
            try:
                return action(device)
            finally:
                del device
        finally:
            comtypes.CoUninitialize()
    except VolumeUnavailable:
        raise
    except Exception:
        raise VolumeUnavailable("Windows audio endpoint unavailable; use Sound Settings or repair installation.") from None

def _state(device):
    percent=float(device.volume_percent)
    if not math.isfinite(percent) or not 0<=percent<=100 or not isinstance(device.id,str) or not device.id:
        raise VolumeUnavailable("Audio endpoint returned invalid state.")
    return VolumeState(device.id,str(device.FriendlyName or "Default output"),percent,bool(device.muted))

def read_volume():
    return _with_device(_state)

def _check_device(device,expected_id):
    if not isinstance(expected_id,str) or not expected_id or device.id!=expected_id:
        raise VolumeUnavailable("Default audio output changed. Refresh before applying changes.")

def set_volume(expected_id,percent,approved=False):
    if approved is not True:
        raise PermissionError("Explicit volume approval required.")
    if type(percent) not in (int,float) or not math.isfinite(percent) or not 0<=percent<=100:
        raise ValueError("Choose a volume from 0 to 100.")
    def apply(device):
        _check_device(device,expected_id)
        device.volume_percent=percent
        return _state(device)
    return _with_device(apply)

def set_mute(expected_id,muted,approved=False):
    if approved is not True:
        raise PermissionError("Explicit mute approval required.")
    if type(muted) is not bool:
        raise ValueError("Mute requires a boolean value.")
    def apply(device):
        _check_device(device,expected_id)
        device.muted=muted
        return _state(device)
    return _with_device(apply)
