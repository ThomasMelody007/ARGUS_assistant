from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile,unittest
from argus_assistant.skill_sdk import main
from argus_assistant.automation import read_skill,parse_skill

class TestSkillSdk(unittest.TestCase):
    def test_create_validate_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder,redirect_stdout(StringIO()):
            path=Path(folder)/"skill.json"
            args=["create",str(path),"--name","Review","--action","System monitoring","--action","Cached global intelligence"]
            self.assertEqual(main(args),0)
            self.assertEqual(read_skill(path).version,2)
            self.assertEqual(main(["validate",str(path)]),0)
            original=path.read_bytes()
            self.assertEqual(main(args),1)
            self.assertEqual(path.read_bytes(),original)
    def test_duplicate_manifest_fields_are_rejected(self):
        with self.assertRaises(ValueError):
            parse_skill('{"name":"A","name":"B","version":1,"action":"System monitoring"}')
