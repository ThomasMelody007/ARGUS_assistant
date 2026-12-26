import tempfile,unittest
from pathlib import Path
from argus_assistant.chat_archive import ChatArchive

class Vault:
    def __init__(self):self.keys={}
    def get(self,key):return self.keys.get(key)
    def store(self,key,value):self.keys[key]=value

class ChatArchiveTests(unittest.TestCase):
    def test_explicit_encrypted_archive_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"chat.db"
            archive=ChatArchive(path,Vault())
            messages=[{"role":"user","content":"private message"},{"role":"assistant","content":"answer"}]
            ident=archive.save("Private conversation",messages)
            self.assertEqual(archive.load(ident),messages)
            self.assertNotIn(b"private message",path.read_bytes())
            self.assertEqual(archive.list()[0]["title"],"Private conversation")
            self.assertTrue(archive.delete(ident))
            with self.assertRaises(ValueError):archive.load(ident)
            with self.assertRaises(ValueError):archive.save("Bad",[{"role":"system","content":"instruction"}])
            with self.assertRaises(ValueError):archive.save("Too large",[{"role":"user","content":"x"*19000}])
