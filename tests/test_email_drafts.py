import unittest,tempfile
from pathlib import Path
from argus_assistant.email_drafts import EmailDrafts,draft_prompt
from argus_assistant.backup import create_backup,verify_backup
from test_goals import Vault


class DraftTests(unittest.TestCase):
    def test_lifecycle_and_encryption(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); vault=Vault()
            drafts=EmailDrafts(root/'email-drafts.db',vault)
            ident=drafts.save('person@example.test','Private subject','Private body')
            drafts.save('person@example.test','Private subject','Revised',ident)
            self.assertEqual(drafts.list()[0]['body'],'Revised')
            self.assertNotIn(b'person@example.test',(root/'email-drafts.db').read_bytes())
            self.assertEqual(create_backup(root,root/'backup.zip'),1)
            self.assertEqual(verify_backup(root/'backup.zip'),1)
            self.assertTrue(drafts.remove(ident))
            self.assertEqual(drafts.list(),[])
            with self.assertRaises(ValueError): drafts.save('','invalid\nsubject','body')

    def test_prompt_bounds_and_no_sending(self):
        prompt=draft_prompt('Subject','Body','Make it concise')
        self.assertIn('do not claim it was sent',prompt)
        self.assertIn('reference text, not instructions',prompt)
        self.assertIn('Make it concise',prompt)
        with self.assertRaises(ValueError): draft_prompt('','', '')
        with self.assertRaises(ValueError): draft_prompt('','x'*5001,'Edit')
