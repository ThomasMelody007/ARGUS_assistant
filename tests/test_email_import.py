import tempfile,unittest
from pathlib import Path
from email.message import EmailMessage
from argus_assistant.email_import import load_eml,email_summary_prompt,LIMIT

class EmailImportTests(unittest.TestCase):
    def test_plaintext_only_and_no_attachments_in_prompt(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            msg=EmailMessage()
            msg["Subject"]="Meeting"
            msg["From"]="private@example.test"
            msg["Date"]="Wed, 01 Jan 2025 09:00:00 +0000"
            msg.set_content("Please review the report by Friday.")
            msg.add_alternative("<img src='https://example.test/tracker'>secret HTML",subtype="html")
            msg.add_attachment(b"ATTACHMENT DATA",maintype="application",subtype="octet-stream",filename="example.bin")
            path=root/"email.eml";path.write_bytes(msg.as_bytes())
            imported=load_eml(path)
            self.assertIn("Friday",imported.body)
            self.assertEqual(imported.attachment_parts,1)
            prompt=email_summary_prompt(imported)
            self.assertIn("Meeting",prompt)
            self.assertIn("Friday",prompt)
            for omitted in ("private@example.test","ATTACHMENT DATA","tracker","secret HTML"):
                self.assertNotIn(omitted,prompt)
            self.assertIn("untrusted data",prompt)
            self.assertFalse((root/"example.bin").exists())
    def test_html_only_and_oversize(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d).resolve()/"html.eml"
            msg=EmailMessage();msg["Subject"]="HTML";msg.set_content("<b>HTML only</b>",subtype="html")
            path.write_bytes(msg.as_bytes())
            imported=load_eml(path)
            self.assertEqual(imported.body,"")
            with self.assertRaises(ValueError):email_summary_prompt(imported)
            path.write_bytes(b"x"*(LIMIT+1))
            with self.assertRaises(ValueError):load_eml(path)
