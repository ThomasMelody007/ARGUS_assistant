"""Explicit encrypted memory-vector snapshot, invalidated on every source mutation."""
from collections import Counter
import hashlib,json
from .semantic import vectors

def _fingerprint(values):
    return hashlib.sha256(json.dumps(values,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

class MemoryVectorIndex:
    def __init__(self,store):
        self.store=store

    @staticmethod
    def _revision(db):
        digest=hashlib.sha256()
        digest.update(str(db.execute("SELECT epoch FROM semantic_epoch WHERE id=1").fetchone()[0]).encode())
        for ident,blob in db.execute("SELECT id,ciphertext FROM memories ORDER BY id"):
            digest.update(ident.encode())
            digest.update(blob)
        return digest.hexdigest()

    def load(self,model,digest,texts):
        """Verify every approved excerpt is still in the source before accessing cache."""
        with self.store.session() as (db,cipher):
            actual=Counter(self.store._decode(cipher,blob)["content"][:2000] for (blob,) in db.execute("SELECT ciphertext FROM memories"))
            if Counter(texts)-actual:
                raise ValueError("Loaded memories changed. Refresh before semantic indexing.")
            db.execute("CREATE TABLE IF NOT EXISTS semantic_cache (id INTEGER PRIMARY KEY CHECK(id=1),ciphertext BLOB NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS semantic_epoch (id INTEGER PRIMARY KEY CHECK(id=1),epoch INTEGER NOT NULL)")
            db.execute("INSERT OR IGNORE INTO semantic_epoch VALUES (1,0)")
            revision=self._revision(db)
            row=db.execute("SELECT ciphertext FROM semantic_cache WHERE id=1").fetchone()
            if row is None:return revision,None
            data=self.store._decode(cipher,row[0])
            if data.get("revision")!=revision or data.get("model")!=model or data.get("digest")!=digest or data.get("fingerprint")!=_fingerprint(texts):
                return revision,None
            return revision,vectors({"embeddings":data["vectors"]},len(texts))

    def save(self,revision,model,digest,texts,rows):
        validated=vectors({"embeddings":[list(row) for row in rows]},len(texts))
        with self.store.session() as (db,cipher):
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='semantic_cache'").fetchone() or self._revision(db)!=revision:
                return False
            item={"revision":revision,"model":model,"digest":digest,"fingerprint":_fingerprint(texts),"vectors":validated}
            db.execute("INSERT INTO semantic_cache VALUES (1,?) ON CONFLICT(id) DO UPDATE SET ciphertext=excluded.ciphertext",(self.store._encode(cipher,item),))
            return True

    def clear(self):
        if not self.store.path.exists():return
        with self.store.session() as (db,_):
            self.store._invalidate_semantics(db)
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='semantic_epoch'").fetchone():
                db.execute("UPDATE semantic_epoch SET epoch=epoch+1 WHERE id=1")


def indexed_rank(provider,index,model,query,texts,limit=10):
    if not isinstance(query,str) or not 1<=len(query.strip())<=1000 or not 1<=len(texts)<=60 or not 1<=limit<=20:
        raise ValueError("Invalid semantic index input")
    excerpts=[text[:2000] for text in texts]
    if any(not excerpt.strip() for excerpt in excerpts):
        raise ValueError("Cannot index empty excerpts.")
    def model_digest():
        return next((row.get("digest") for row in provider.catalog() if row["name"]==model),None)
    digest=model_digest()
    if not digest:
        raise ValueError("Installed model digest unavailable; use non-persistent semantic search.")
    revision,cached=index.load(model,digest,excerpts)
    query_vector=provider.embed(model,[query.strip()])[0]
    if cached is None:
        cached=[]
        for offset in range(0,len(excerpts),16):
            cached.extend(provider.embed(model,excerpts[offset:offset+16]))
        if len(cached)!=len(excerpts):
            raise ValueError("Unexpected embedding count")
        if any(len(row)!=len(query_vector) for row in cached):
            raise ValueError("Embedding model returned inconsistent dimensions")
        if model_digest()!=digest:
            raise ValueError("Local model changed during indexing. Try again.")
        saved=index.save(revision,model,digest,excerpts,cached)
    else:
        if model_digest()!=digest:
            raise ValueError("Local model changed during search. Try again.")
        saved=True
    if any(len(row)!=len(query_vector) for row in cached):
        raise ValueError("Embedding model returned inconsistent dimensions")
    if not saved:
        raise ValueError("Source or encrypted index changed during indexing. Reload before searching.")
    return sorted([(i,sum(a*b for a,b in zip(row,query_vector))) for i,row in enumerate(cached)],key=lambda row:row[1],reverse=True)[:limit]


class DocumentVectorIndex:
    """One encrypted cache of explicitly loaded excerpts, not a file crawler.

    Reopening the same passage text and model permits reuse; changed excerpts
    or their order invalidate the cache. No path, document text or query is
    stored. The revision prevents a concurrent clear from resurrecting data.
    """
    def __init__(self, store):
        self.store = store

    @staticmethod
    def _setup(db):
        db.execute("CREATE TABLE IF NOT EXISTS document_vectors (id INTEGER PRIMARY KEY CHECK(id=1), ciphertext BLOB NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS document_vector_epoch (id INTEGER PRIMARY KEY CHECK(id=1), epoch INTEGER NOT NULL)")
        db.execute("INSERT OR IGNORE INTO document_vector_epoch VALUES (1,0)")

    def load(self, model, digest, texts):
        with self.store.session() as (db, cipher):
            self._setup(db)
            revision = db.execute("SELECT epoch FROM document_vector_epoch WHERE id=1").fetchone()[0]
            row = db.execute("SELECT ciphertext FROM document_vectors WHERE id=1").fetchone()
            if row is None:
                return revision, None
            item = self.store._decode(cipher, row[0])
            if (item.get("model"),item.get("digest"),item.get("fingerprint")) != (model,digest,_fingerprint(texts)):
                # Remove superseded material immediately, not after inference.
                db.execute("DELETE FROM document_vectors")
                db.execute("UPDATE document_vector_epoch SET epoch=epoch+1 WHERE id=1")
                return revision+1, None
            return revision, vectors({"embeddings":item["vectors"]},len(texts))

    def save(self, revision, model, digest, texts, rows):
        checked = vectors({"embeddings":[list(row) for row in rows]},len(texts))
        with self.store.session() as (db,cipher):
            self._setup(db)
            current = db.execute("SELECT epoch FROM document_vector_epoch WHERE id=1").fetchone()[0]
            if revision != current:
                return False
            value = {"model":model,"digest":digest,"fingerprint":_fingerprint(texts),"vectors":checked}
            db.execute("INSERT INTO document_vectors VALUES (1,?) ON CONFLICT(id) DO UPDATE SET ciphertext=excluded.ciphertext",
                       (self.store._encode(cipher,value),))
            db.execute("UPDATE document_vector_epoch SET epoch=epoch+1 WHERE id=1")
            return True

    def clear(self):
        if not self.store.path.exists():
            return
        with self.store.session() as (db,_):
            self._setup(db)
            db.execute("DELETE FROM document_vectors")
            db.execute("UPDATE document_vector_epoch SET epoch=epoch+1 WHERE id=1")
