"""Review and request normal closure of visible applications in this session."""
from dataclasses import dataclass
import ctypes
import os
import sys
import psutil
from .computer import _close_visible_windows


@dataclass(frozen=True)
class ProcessIdentity:
    pid: int
    name: str
    created: float
    memory: int


def _session(pid):
    if sys.platform != "win32":
        raise RuntimeError("Process closure requires Windows.")
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    fn = kernel.ProcessIdToSessionId
    fn.argtypes = [wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    fn.restype = wintypes.BOOL
    result = wintypes.DWORD()
    if not fn(pid, ctypes.byref(result)):
        raise RuntimeError("Could not establish Windows session.")
    return result.value


def _eligible(process, owner, session):
    if process.pid <= 4 or process.pid == os.getpid():
        return False
    return process.username().casefold() == owner.casefold() and _session(process.pid) == session


def review_processes():
    owner = psutil.Process().username()
    session = _session(os.getpid())
    rows = []
    for process in psutil.process_iter():
        try:
            if not _eligible(process, owner, session):
                continue
            rows.append(ProcessIdentity(process.pid, process.name(), process.create_time(), process.memory_info().rss))
        except (psutil.Error, OSError, RuntimeError):
            continue
        if len(rows) >= 500:
            break
    return sorted(rows,key=lambda row:row.memory,reverse=True)


def request_close(identity, approved=False):
    if approved is not True:
        raise PermissionError("Explicit normal-close approval required.")
    if not isinstance(identity, ProcessIdentity) or sys.platform != "win32":
        raise ValueError("A Windows process reviewed in this session is required.")
    owner = psutil.Process().username()
    session = _session(os.getpid())

    class ReviewedProcess:
        pid = identity.pid
        def poll(self):
            try:
                # Re-open process identity before each use; do not trust a
                # saved psutil object's cached create_time after PID recycling.
                current = psutil.Process(self.pid)
                if current.create_time() != identity.created or current.name() != identity.name:
                    return 1
                return None if _eligible(current,owner,session) else 1
            except (psutil.Error,OSError,RuntimeError):
                return 1

    process = ReviewedProcess()
    if process.poll() is not None:
        raise RuntimeError("Process changed, exited or is not eligible.")
    return _close_visible_windows(process)
