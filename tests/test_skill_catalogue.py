import tempfile
from pathlib import Path
import unittest
from argus_assistant.automation import Skill,Workflow
from argus_assistant.skill_catalogue import SkillCatalogue

class SkillCatalogueTests(unittest.TestCase):
    def test_save_replace_remove_does_not_install(self):
        from argus_assistant.storage import get_setting
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"settings.db"
            catalog=SkillCatalogue(path)
            first=Skill("Example","System monitoring")
            catalog.save(first)
            self.assertEqual(catalog.list(),[first])
            replacement=Workflow("example",("Cached global intelligence","Defensive cyber catalog"))
            with self.assertRaises(ValueError):catalog.save(replacement)
            catalog.save(replacement,True)
            self.assertEqual(catalog.list(),[replacement])
            self.assertIsNone(get_setting(path,"installed_skill"))
            with self.assertRaises(PermissionError):catalog.remove("example")
            self.assertTrue(catalog.remove("example",True))
            self.assertEqual(catalog.list(),[])
