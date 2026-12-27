"""Local saved-record inventory and reviewed atomic logical deletion."""
from contextlib import closing
from dataclasses import dataclass
import hashlib,sqlite3
from pathlib import Path
from .recovery_audit import KEYS,TABLES,MAX_RECORDS,MAX_VALUE,MAX_TOTAL
from .file_management import _regular_path


@dataclass(frozen=True)
class RecordInventory:
    database:str
    records:int
    caches:int
    fingerprint:str


def _snapshot(db,name):
    schema={row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    digest=hashlib.sha256()
    count=caches=total=0
    for table in TABLES:
        if table not in schema:continue
        digest.update(table.encode("ascii")+b"\0")
        for ident,length,blob in db.execute(f"SELECT id,length(ciphertext),CASE WHEN length(ciphertext)<=? THEN ciphertext END FROM {table} ORDER BY id LIMIT ?",(MAX_VALUE,MAX_RECORDS+1)):
            if count+caches>=MAX_RECORDS or type(length) is not int or length>MAX_VALUE or total+length>MAX_TOTAL or not isinstance(blob,bytes):
                raise ValueError("Inventory exceeds safe verification limit")
            digest.update(str(ident).encode("utf-8")+b"\0")
            digest.update(hashlib.sha256(blob).digest())
            if table=="memories":count+=1
            else:caches+=1
            total+=length
    return RecordInventory(name,count,caches,digest.hexdigest())


def inventory(root):
    root=Path(root)
    results=[]
    for name in sorted(KEYS):
        path=root/name
        if not path.exists():
            results.append((name,None,"Not created"))
            continue
        try:
            safe=_regular_path(path)
            with closing(sqlite3.connect(safe.as_uri()+"?mode=ro",uri=True,timeout=3)) as db:
                db.execute("PRAGMA trusted_schema=OFF")
                db.execute("BEGIN")
                result=_snapshot(db,name)
            results.append((name,result,"Available"))
        except Exception:results.append((name,None,"Unavailable or above limit"))
    return tuple(results)


def erase_records(root,review,confirmation,*,approved=False):
    if approved is not True or not isinstance(review,RecordInventory) or review.database not in KEYS or confirmation!="ERASE "+review.database:
        raise PermissionError("Explicit matching deletion confirmation required.")
    if not review.records and not review.caches:raise ValueError("No records to erase")
    path=_regular_path(Path(root)/review.database)
    with closing(sqlite3.connect(path.as_uri()+"?mode=rw",uri=True,timeout=3)) as db:
        with db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA secure_delete=ON")
            db.execute("BEGIN IMMEDIATE")
            current=_snapshot(db,review.database)
            if current!=review:raise ValueError("Records changed. Refresh and review again.")
            schema={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for table in TABLES:
                if table in schema:db.execute(f"DELETE FROM {table}")
            if "semantic_epoch" in schema:db.execute("UPDATE semantic_epoch SET epoch=epoch+1 WHERE id=1")
    return review.records,review.caches
