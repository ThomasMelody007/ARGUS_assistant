import unittest
from unittest.mock import patch
from argus_assistant.computer import website_url,launch_utility,processes,open_settings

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
