import os,sys,unittest
from unittest.mock import patch
from argus_assistant.computer import website_url,launch_utility,processes,open_settings,TrackedUtilities

class ComputerTests(unittest.TestCase):
    def test_website_validation(self):
        self.assertEqual(website_url("https://example.com/test"),"https://example.com/test")
        for value in ("file:///C:/Windows", "http://example.com", "https://user:pass@example.com", "https://example.com\nfoo","https://example.com\\evil"):
            with self.assertRaises(ValueError):website_url(value)

    def test_no_unapproved_or_arbitrary_execution(self):
        with patch("argus_assistant.computer.subprocess.Popen") as launch:
            for name,approved in [("Notepad",False),("cmd.exe",True)]:
                with self.assertRaises(PermissionError):launch_utility(name,approved)
            launch.assert_not_called()

    def test_read_only_process_limit(self):
        rows=processes(5)
        self.assertLessEqual(len(rows),5)
        self.assertTrue(all(set(row)=={"pid","name","rss"} for row in rows))
    def test_website_rejects_markup(self):
        with self.assertRaises(ValueError):
            website_url('https://example.com/<img>')


    def test_windows_settings_require_approval_and_allowlisted_destination(self):
        with patch("argus_assistant.computer.sys.platform","win32"), patch("argus_assistant.computer.os.startfile",create=True) as launch:
            with self.assertRaises(PermissionError):open_settings("Sound")
            with self.assertRaises(PermissionError):open_settings("ms-settings:unknown",True)
            launch.assert_not_called()
            open_settings("Sound",True)
            launch.assert_called_once_with("ms-settings:sound")


    def test_tracked_utility_close_only_approved_owned_process(self):
        from unittest.mock import Mock
        child=Mock()
        child.poll.return_value=None
        registry=TrackedUtilities()
        with patch("argus_assistant.computer.launch_utility",return_value=child) as launch, patch("argus_assistant.computer._close_visible_windows",return_value=1) as close:
            self.assertEqual(registry.close("Notepad",True),0)
            with self.assertRaises(PermissionError):registry.launch("Notepad")
            launch.assert_not_called()
            close.assert_not_called()
            registry.launch("Notepad",True)
            with self.assertRaises(RuntimeError):registry.launch("Notepad",True)
            with self.assertRaises(PermissionError):registry.close("Notepad")
            self.assertEqual(registry.close("Calculator",True),0)
            close.assert_not_called()
            self.assertEqual(registry.close("Notepad",True),1)
            close.assert_called_once_with(child)
            child.poll.return_value=0
            self.assertEqual(registry.close("Notepad",True),0)


    @unittest.skipUnless(sys.platform=="win32","Native Windows child-window closure")
    def test_graceful_close_of_real_test_window(self):
        import subprocess,tempfile,time
        from pathlib import Path
        from argus_assistant.computer import _close_visible_windows
        with tempfile.TemporaryDirectory() as tmp:
            ready=Path(tmp)/"ready"
            script=r"""
import ctypes as c
from ctypes import wintypes as w
import sys,time
from pathlib import Path
user=c.WinDLL("user32",use_last_error=True)
user.CreateWindowExW.argtypes=[w.DWORD,w.LPCWSTR,w.LPCWSTR,w.DWORD,c.c_int,c.c_int,c.c_int,c.c_int,w.HWND,w.HMENU,w.HINSTANCE,c.c_void_p]
user.CreateWindowExW.restype=w.HWND
user.IsWindow.argtypes=[w.HWND]
user.IsWindow.restype=w.BOOL
user.IsWindowVisible.argtypes=[w.HWND]
user.IsWindowVisible.restype=w.BOOL
user.PeekMessageW.argtypes=[c.POINTER(w.MSG),w.HWND,w.UINT,w.UINT,w.UINT]
user.PeekMessageW.restype=w.BOOL
user.TranslateMessage.argtypes=[c.POINTER(w.MSG)]
user.DispatchMessageW.argtypes=[c.POINTER(w.MSG)]
user.DispatchMessageW.restype=c.c_ssize_t
# Built-in native top-level class: no Qt platform-plugin visibility/owner ambiguity.
hwnd=user.CreateWindowExW(0,"STATIC","ARGUS isolated test window",0x10CF0000,40,40,200,100,None,None,None,None)
if not hwnd or not user.IsWindowVisible(hwnd):
    raise c.WinError(c.get_last_error())
Path(sys.argv[1]).write_text(str(hwnd))
msg=w.MSG()
deadline=time.monotonic()+30
while user.IsWindow(hwnd) and time.monotonic()<deadline:
    while user.PeekMessageW(c.byref(msg),None,0,0,1):
        user.TranslateMessage(c.byref(msg))
        user.DispatchMessageW(c.byref(msg))
    time.sleep(.02)
sys.exit(1 if user.IsWindow(hwnd) else 0)
"""
            # On Windows venv python.exe is a redirector: its PID is not
            # the interpreter that owns the native window. Use the actual
            # base Python executable (fixture needs only the stdlib).
            executable=getattr(sys,"_base_executable",sys.executable)
            child=subprocess.Popen([executable,"-c",script,str(ready)],
                                   env=os.environ.copy(),
                                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                deadline=time.monotonic()+15
                while not ready.exists() and child.poll() is None and time.monotonic()<deadline:
                    time.sleep(.05)
                self.assertTrue(ready.exists(),"Isolated native Win32 window did not start.")
                self.assertIsNone(child.poll())
                # Wait for a complete native window, not merely a Qt event-loop marker.
                hwnd=int(ready.read_text())
                import ctypes
                from ctypes import wintypes as w
                user=ctypes.WinDLL("user32",use_last_error=True)
                user.IsWindowVisible.argtypes=[w.HWND]
                user.IsWindowVisible.restype=w.BOOL
                user.GetWindowThreadProcessId.argtypes=[w.HWND,ctypes.POINTER(w.DWORD)]
                user.GetWindowThreadProcessId.restype=w.DWORD
                pid=w.DWORD()
                user.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
                self.assertEqual(pid.value,child.pid,"Native fixture window owner mismatch.")
                self.assertTrue(user.IsWindowVisible(hwnd),"Native test window is not visible to parent.")
                self.assertGreater(_close_visible_windows(child),0,"Visible native window was not found or close message denied.")
                self.assertEqual(child.wait(timeout=10),0)
            finally:
                if child.poll() is None:
                    child.terminate() # Only teardown of this isolated generated test child.
                    child.wait(timeout=5)
