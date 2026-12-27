import unittest
from unittest.mock import patch,Mock
from argus_assistant.process_review import ProcessIdentity,request_close

class ProcessReviewTests(unittest.TestCase):
    def test_explicit_approval_and_identity(self):
        identity=ProcessIdentity(123,"test.exe",12.0,500)
        with self.assertRaises(PermissionError):
            request_close(identity)
        owner=Mock()
        owner.username.return_value="test"
        process=Mock(pid=123)
        process.name.return_value="test.exe"
        process.username.return_value="test"
        process.create_time.return_value=12.0
        with patch("argus_assistant.process_review.sys.platform","win32"),patch("argus_assistant.process_review._session",return_value=1),patch("argus_assistant.process_review.psutil.Process",side_effect=lambda pid=None:owner if pid is None else process),patch("argus_assistant.process_review._close_visible_windows",return_value=1) as close:
            self.assertEqual(request_close(identity,approved=True),1)
            process.create_time.return_value=13
            with self.assertRaises(RuntimeError):request_close(identity,approved=True)
            process.create_time.return_value=12
            process.username.return_value="other"
            with self.assertRaises(RuntimeError):request_close(identity,approved=True)
            close.assert_called_once()
