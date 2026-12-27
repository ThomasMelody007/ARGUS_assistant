"""Read-only authentication of archived records with existing local vault keys."""
from contextlib import closing
from dataclasses import dataclass
import sqlite3
from cryptography.fernet import Fernet,InvalidToken
from .backup import _verified_files
from .encrypted_backup import _authenticated_zip

KEYS={
    "memory.db":"memory-encryption-key","planner.db":"planner-encryption-key",
    "finance.db":"finance-encryption-key","investments.db":"investments-encryption-key",
    "habits.db":"habits-encryption-key","timetable.db":"timetable-encryption-key",
    "chat.db":"chat-history-encryption-key","goals.db":"goals-encryption-key",
    "briefing.db":"briefing-encryption-key","email-drafts.db":"email-drafts-encryption-key",
    "research.db":"research-encryption-key","routines.db":"routines-encryption-key",
    "forecast.db":"forecast-encryption-key","integrations.db":"integrations-encryption-key",
}
TABLES=("memories","semantic_cache","document_vectors")
MAX_RECORDS=5000
MAX_VALUE=16*1024*1024
MAX_TOTAL=128*1024*1024


@dataclass(frozen=True)
class RecoveryCheck:
    database:str
    status:str
    authenticated:int


def _check_database(path,key_name,credentials):
    count=total=0
    try:
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            schema={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            tables=[t for t in TABLES if t in schema]
            if not tables:return RecoveryCheck(path.name,"No recognised encrypted record tables",0)
            cipher=None
            for table in tables:
                # Fixed allowlisted table names and bounded ciphertext size. No SQL from archive contents.
                for length,blob in db.execute(f"SELECT length(ciphertext), CASE WHEN length(ciphertext)<=? THEN ciphertext END FROM {table} LIMIT ?",(MAX_VALUE,MAX_RECORDS+1)):
                    if count>=MAX_RECORDS or type(length) is not int or length>MAX_VALUE or total+length>MAX_TOTAL:
                        return RecoveryCheck(path.name,"Partial: local verification limit reached",count)
                    if cipher is None:
                        key=credentials.get(key_name)
                        if not key:return RecoveryCheck(path.name,"Missing original vault key",count)
                        cipher=Fernet(key.encode("ascii"))
                    try:cipher.decrypt(blob)
                    except (InvalidToken,TypeError):return RecoveryCheck(path.name,"Authentication failed: key mismatch or damaged record",count)
                    count+=1
                    total+=length
            return RecoveryCheck(path.name,"Authenticated all recognised records" if count else "No encrypted records to check",count)
    except Exception:
        return RecoveryCheck(path.name,"Unavailable: archive schema or vault access",count)


def _audit_zip(path,credentials):
    with _verified_files(path) as (root,names):
        return tuple(_check_database(root/name,KEYS[name],credentials) if name in KEYS
                     else RecoveryCheck(name,"Not a personal-record encrypted store",0) for name in sorted(names))


def audit_recovery(path,credentials,*,approved=False,password=None):
    if approved is not True:raise PermissionError("Approve local vault-key recovery check.")
    if password is None:return _audit_zip(path,credentials)
    with _authenticated_zip(path,password) as archive:return _audit_zip(archive,credentials)
