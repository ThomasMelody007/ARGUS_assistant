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
    subprocess.Popen([str(path)],shell=False,close_fds=True)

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
