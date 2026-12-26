import unittest,tempfile
from pathlib import Path
from datetime import datetime,timezone
from argus_assistant.briefing_history import BriefingHistory
from argus_assistant.backup import create_backup, verify_backup

class Vault:
    def __init__(self): self.keys = {}
    def get(self,key): return self.keys.get(key)
    def store(self,key,value): self.keys[key] = value

class HistoryTests(unittest.TestCase):
    def test_explicit_archive_and_backup(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            vault=Vault()
            history=BriefingHistory(root/'briefing.db',vault)
            ident=history.save('Personal briefing text',datetime(2026,12,26,tzinfo=timezone.utc))
            self.assertEqual(BriefingHistory(root/'briefing.db',vault).list()[0]['content'],'Personal briefing text')
            self.assertNotIn(b'Personal briefing text',(root/'briefing.db').read_bytes())
            self.assertEqual(create_backup(root,root/'backup.zip'),1)
            self.assertEqual(verify_backup(root/'backup.zip'),1)
            self.assertTrue(history.remove(ident))
            self.assertEqual(history.list(),[])
            with self.assertRaises(ValueError): history.save(' ')
            with self.assertRaises(ValueError): history.save('x'*20001)

    def test_research_archive_separate_key(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); vault=Vault()
            history=BriefingHistory(root/'research.db',vault,kind='research')
            history.save('Evidence with source line 2')
            self.assertIn('research-encryption-key',vault.keys)
            self.assertNotIn('briefing-encryption-key',vault.keys)
            self.assertEqual(history.list()[0]['category'],'research')
            self.assertEqual(create_backup(root,root/'backup.zip'),1)
            self.assertEqual(verify_backup(root/'backup.zip'),1)
