import tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from argus_assistant.selected_app import SelectedApp,executable_path

class SelectedAppTests(unittest.TestCase):
    def test_local_path_and_approval(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();app=root/"Example.exe";app.write_bytes(b"test fixture only")
            script=root/"example.bat";script.write_text("test")
            for value in ("notepad.exe",script):
                with self.assertRaises(ValueError):executable_path(value)
            self.assertEqual(executable_path(app),app)
            session=SelectedApp()
            child=Mock(pid=123);child.poll.return_value=None
            with patch("argus_assistant.selected_app.sys.platform","win32"),patch("argus_assistant.selected_app.subprocess.Popen",return_value=child) as launch,patch("argus_assistant.selected_app._close_visible_windows",return_value=1) as close:
                with self.assertRaises(PermissionError):session.launch(app)
                launch.assert_not_called()
                self.assertEqual(session.launch(app,True),123)
                launch.assert_called_once_with([str(app)],cwd=str(root),shell=False,close_fds=True)
                with self.assertRaises(RuntimeError):session.launch(app,True)
                with self.assertRaises(PermissionError):session.close()
                close.assert_not_called()
                self.assertEqual(session.close(True),1)
                close.assert_called_once_with(child)
                child.poll.return_value=0
                self.assertEqual(session.close(True),0)
    def test_symbolic_executable_path_denied(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();app=root/"app.exe";app.write_bytes(b"test")
            link=root/"link.exe"
            try:link.symlink_to(app)
            except OSError:self.skipTest("Symlink creation unavailable")
            with self.assertRaises(ValueError):executable_path(link)
