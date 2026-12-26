import unittest
from argus_assistant.privacy_lock import PrivacyLock,KEY

class Vault:
    def __init__(self):self.keys={}
    def get(self,key):return self.keys.get(key)
    def store(self,key,value):self.keys[key]=value
    def delete(self,key):del self.keys[key]

class PrivacyLockTests(unittest.TestCase):
    def test_pin_hash_change_and_disable(self):
        vault=Vault()
        lock=PrivacyLock(vault)
        self.assertFalse(lock.configured())
        with self.assertRaises(ValueError):lock.set_pin("123")
        lock.set_pin("123456")
        self.assertNotIn("123456",vault.keys[KEY])
        self.assertTrue(lock.verify("123456"))
        self.assertFalse(lock.verify("123457"))
        with self.assertRaises(PermissionError):lock.set_pin("987654")
        lock.set_pin("987654","123456")
        self.assertFalse(lock.verify("123456"))
        self.assertTrue(lock.verify("987654"))
        with self.assertRaises(PermissionError):lock.disable("123456")
        lock.disable("987654")
        self.assertFalse(lock.configured())
