import tempfile,unittest
from pathlib import Path
from argus_assistant.memory import MemoryStore
from argus_assistant.semantic_index import MemoryVectorIndex,indexed_rank

class Vault:
    def __init__(self):self.values={}
    def get(self,key):return self.values.get(key)
    def store(self,key,value):self.values[key]=value

class Provider:
    def __init__(self):self.calls=[];self.digest="a"*64
    def catalog(self):return [{"name":"fixture","size":1,"digest":self.digest}]
    def embed(self,model,values):
        self.calls.append(list(values))
        return [(1.,0.) if "CPU" in value else (0.,1.) for value in values]

class IndexTests(unittest.TestCase):
    def test_encrypted_reuse_model_identity_and_invalidation(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"memory.db";vault=Vault();store=MemoryStore(path,vault)
            memory=store.save("Private hardware","CPU private excerpt");store.save("Private sports","Golf private excerpt")
            index=MemoryVectorIndex(store);provider=Provider();texts=["CPU private excerpt","Golf private excerpt"]
            self.assertEqual(indexed_rank(provider,index,"fixture","CPU",texts)[0][0],0)
            self.assertEqual(len(provider.calls),2)
            self.assertEqual(indexed_rank(provider,MemoryVectorIndex(MemoryStore(path,vault)),"fixture","CPU",texts)[0][0],0)
            self.assertEqual(len(provider.calls),3)
            self.assertNotIn(b"CPU private excerpt",path.read_bytes())
            provider.digest="b"*64
            indexed_rank(provider,index,"fixture","CPU",texts)
            self.assertEqual(len(provider.calls),5)
            store.delete(memory)
            with self.assertRaises(ValueError):indexed_rank(provider,index,"fixture","CPU",texts)
            with store.session() as (db,_):self.assertEqual(db.execute("SELECT COUNT(*) FROM semantic_cache").fetchone()[0],0)
            indexed_rank(provider,index,"fixture","Golf",[texts[1]])
            index.clear()
            with store.session() as (db,_):self.assertEqual(db.execute("SELECT COUNT(*) FROM semantic_cache").fetchone()[0],0)

    def test_race_cannot_persist_stale_vectors(self):
        with tempfile.TemporaryDirectory() as d:
            store=MemoryStore(Path(d)/"memory.db",Vault())
            ident=store.save("Test","CPU")
            index=MemoryVectorIndex(store)
            revision,_=index.load("fixture","a",["CPU"])
            store.save("Test","Changed",memory_id=ident)
            self.assertFalse(index.save(revision,"fixture","a",["CPU"],[(1.,0.)]))
            revision,_=index.load("fixture","a",["Changed"])
            index.clear()
            self.assertFalse(index.save(revision,"fixture","a",["Changed"],[(1.,0.)]))

class DocumentIndexTests(unittest.TestCase):
    def test_reuse_changed_text_clear_and_missing_key(self):
        from argus_assistant.semantic_index import DocumentVectorIndex
        from argus_assistant.memory import MemoryUnavailable
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"research.db"
            vault=Vault()
            store=MemoryStore(path,vault,key_name="research-encryption-key")
            index=DocumentVectorIndex(store)
            provider=Provider()
            texts=["CPU private passage","Golf private passage"]
            self.assertEqual(indexed_rank(provider,index,"fixture","CPU",texts)[0][0],0)
            self.assertEqual(len(provider.calls),2)
            indexed_rank(provider,DocumentVectorIndex(store),"fixture","Golf",texts)
            self.assertEqual(len(provider.calls),3)
            self.assertNotIn(b"private passage",path.read_bytes())
            revision,_=index.load("fixture",provider.digest,texts)
            index.clear()
            self.assertFalse(index.save(revision,"fixture",provider.digest,texts,[(1.,0.),(0.,1.)]))
            indexed_rank(provider,index,"fixture","Golf",texts)
            revised=["Changed passage"]
            revision,cached=index.load("fixture",provider.digest,revised)
            self.assertIsNone(cached)
            with store.session() as (db,_):
                self.assertEqual(db.execute("SELECT COUNT(*) FROM document_vectors").fetchone()[0],0)
            indexed_rank(provider,index,"fixture","Golf",revised)
            vault.values.clear()
            with self.assertRaises(MemoryUnavailable):
                index.load("fixture",provider.digest,revised)
