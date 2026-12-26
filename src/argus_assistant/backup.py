"""Copy local databases without exporting credential-vault secrets."""
from contextlib import closing
from datetime import datetime,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sqlite3,zipfile

DATABASES=("settings.db","memory.db","planner.db","finance.db","investments.db","osiris.db","habits.db","timetable.db")

def create_backup(root,target):
    root,target=Path(root).resolve(),Path(target).resolve()
    if target.exists() or target.suffix.lower()!=".zip":
        raise ValueError("Choose a new ZIP backup path")
    with TemporaryDirectory(prefix="argus-backup-") as temp:
        files=[]
        for name in DATABASES:
            source=root/name
            if not source.is_file() or source.is_symlink():
                continue
            copy=Path(temp)/name
            with closing(sqlite3.connect(source.as_uri()+"?mode=ro",uri=True)) as origin, closing(sqlite3.connect(copy)) as dest:
                origin.backup(dest)
                if dest.execute("PRAGMA quick_check").fetchone()!=("ok",):
                    raise ValueError("Local database consistency check failed")
            files.append(copy)
        if not files:
            raise ValueError("No ARGUS databases found")
        created=False
        try:
            with target.open("xb") as stream:
                created=True
                with zipfile.ZipFile(stream,"w",zipfile.ZIP_DEFLATED) as archive:
                    archive.writestr("manifest.json",json.dumps({"format":1,"created":datetime.now(timezone.utc).isoformat(),"databases":[f.name for f in files],"credentials_included":False}))
                    for file in files:
                        archive.write(file,file.name)
        except Exception:
            if created:
                target.unlink(missing_ok=True)
            raise
        return len(files)
