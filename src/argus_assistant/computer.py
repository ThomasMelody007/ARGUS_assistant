"""Bounded Windows utilities. Never execute AI-supplied command lines."""
from pathlib import Path
import ctypes,sys,subprocess,os
from urllib.parse import urlsplit
import psutil

APPS={"Notepad":"notepad.exe","Calculator":"calc.exe","Task Manager":"taskmgr.exe"}

def system_directory():
    if sys.platform!="win32":
        raise RuntimeError("Windows utilities unavailable")
    buffer=ctypes.create_unicode_buffer(32768)
    size=ctypes.windll.kernel32.GetSystemDirectoryW(buffer,len(buffer))
    if not 0<size<len(buffer):
        raise RuntimeError("System directory unavailable")
    return Path(buffer.value)

def launch_utility(name,approved=False):
    if approved is not True or name not in APPS:
        raise PermissionError("Utility is unavailable or not approved")
    path=system_directory()/APPS[name]
    if not path.is_file():
        raise RuntimeError("Windows utility unavailable")
    return subprocess.Popen([str(path)],shell=False,close_fds=True)

def website_url(value):
    if not isinstance(value,str) or len(value)>2048 or any(ord(c)<33 or ord(c)==127 or c in '<>"' for c in value):
        raise ValueError("Enter a valid HTTPS website")
    url=urlsplit(value)
    if url.scheme!="https" or not url.hostname or url.username or url.password or "\\" in value:
        raise ValueError("Only HTTPS websites without embedded credentials are supported")
    return value

def processes(limit=300):
    if type(limit) is not int or not 1<=limit<=500:
        raise ValueError("Invalid process limit")
    rows=[]
    for process in psutil.process_iter(["pid","name","memory_info"]):
        try:
            info=process.info
            mem=info.get("memory_info")
            rows.append({"pid":info["pid"],"name":info.get("name") or "Unavailable","rss":mem.rss if mem else None})
        except (psutil.NoSuchProcess,psutil.AccessDenied):
            continue
        if len(rows)>=limit:
            break
    return sorted(rows,key=lambda r:r["rss"] or 0,reverse=True)


# Fixed documented Windows settings destinations. No arbitrary protocol or commands.
SETTINGS_PAGES={
    "Sound":"ms-settings:sound",
    "Volume mixer":"ms-settings:apps-volume",
    "Display":"ms-settings:display",
    "System information":"ms-settings:about",
    "Default input device":"ms-settings:sound-defaultinputproperties",
}

def open_settings(name,approved=False):
    if approved is not True or name not in SETTINGS_PAGES:
        raise PermissionError("Settings page is unavailable or not approved.")
    if sys.platform!="win32":
        raise RuntimeError("Windows Settings is unavailable.")
    os.startfile(SETTINGS_PAGES[name])


def _close_visible_windows(process):
    """Request normal WM_CLOSE only for the exact still-running child process."""
    if sys.platform!="win32":
        raise RuntimeError("Native window closure is available only on Windows.")
    if process.poll() is not None:
        return 0
    from ctypes import wintypes as w
    user=ctypes.WinDLL("user32",use_last_error=True)
    callback_type=ctypes.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    user.EnumWindows.argtypes=[callback_type,w.LPARAM]
    user.EnumWindows.restype=w.BOOL
    user.GetWindowThreadProcessId.argtypes=[w.HWND,ctypes.POINTER(w.DWORD)]
    user.GetWindowThreadProcessId.restype=w.DWORD
    user.IsWindowVisible.argtypes=[w.HWND]
    user.IsWindowVisible.restype=w.BOOL
    user.GetWindow.argtypes=[w.HWND,w.UINT]
    user.GetWindow.restype=w.HWND
    user.PostMessageW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
    user.PostMessageW.restype=w.BOOL
    windows=[]
    def owned(hwnd):
        pid=w.DWORD()
        return user.GetWindowThreadProcessId(hwnd,ctypes.byref(pid)) and pid.value==process.pid
    @callback_type
    def collect(hwnd,_):
        if owned(hwnd) and user.IsWindowVisible(hwnd) and not user.GetWindow(hwnd,4): # GW_OWNER
            windows.append(hwnd)
        return True
    if not user.EnumWindows(collect,0):
        raise RuntimeError("Window discovery failed.")
    count=0
    for hwnd in windows[:16]:
        if process.poll() is not None:
            break
        if owned(hwnd) and user.IsWindowVisible(hwnd) and user.PostMessageW(hwnd,0x0010,0,0): # WM_CLOSE
            count+=1
    return count


class TrackedUtilities:
    """Only utilities opened through this object can receive a close request."""
    def __init__(self):
        self._children={}

    def launch(self,name,approved=False):
        if approved is not True or name not in APPS:
            raise PermissionError("Utility not approved.")
        previous=self._children.get(name)
        if previous is not None and previous.poll() is None:
            raise RuntimeError("A tracked instance is already running.")
        child=launch_utility(name,approved=True)
        self._children[name]=child

    def close(self,name,approved=False):
        if approved is not True or name not in APPS:
            raise PermissionError("Closure not approved.")
        child=self._children.get(name)
        if child is None or child.poll() is not None:
            self._children.pop(name,None)
            return 0
        return _close_visible_windows(child)
