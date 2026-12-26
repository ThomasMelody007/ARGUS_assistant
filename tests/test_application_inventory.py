import unittest,sys
from argus_assistant.application_inventory import installed_apps


class Key:
    def __init__(self,items):self.items=items
    def __enter__(self):return self
    def __exit__(self,*a):pass


class Registry:
    HKEY_CURRENT_USER='user';HKEY_LOCAL_MACHINE='machine'
    KEY_WOW64_64KEY=1;KEY_WOW64_32KEY=2;KEY_READ=4
    data={'one':{'DisplayName':'Example editor','DisplayVersion':'1.0','Publisher':'Example','UninstallString':'Never execute'},'two':{'DisplayName':'Hidden','SystemComponent':1},'three':{'DisplayName':'Another app'}}
    def OpenKey(self,root,path,*a):
        return Key(self.data if isinstance(root,str) else root.items[path])
    def QueryInfoKey(self,key):return (len(key.items),0,0)
    def EnumKey(self,key,index):return list(key.items)[index]
    def QueryValueEx(self,key,field):
        assert field in ('DisplayName','DisplayVersion','Publisher','SystemComponent')
        if field not in key.items:raise OSError('missing')
        return key.items[field],0


class ApplicationTests(unittest.TestCase):
    def test_metadata_only_dedup_and_bounds(self):
        rows,limited=installed_apps(registry=Registry())
        self.assertEqual([r['name'] for r in rows],['Another app','Example editor'])
        self.assertFalse(limited)
        self.assertTrue(installed_apps(1,Registry())[1])
        with self.assertRaises(ValueError):installed_apps(0,Registry())

    @unittest.skipUnless(sys.platform=='win32','Windows registry only')
    def test_real_registry_read(self):
        rows,limited=installed_apps(5)
        self.assertLessEqual(len(rows),5)
        self.assertTrue(all(set(r)=={'name','version','publisher'} for r in rows))
