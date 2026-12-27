"""Copy local databases without exporting credential-vault secrets."""
from contextlib import closing, contextmanager
from datetime import datetime,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sqlite3,zipfile,shutil
from .file_management import create_folder

DATABASES=("settings.db","memory.db","planner.db","finance.db","investments.db","osiris.db","habits.db","timetable.db","chat.db","goals.db","briefing.db","email-drafts.db","research.db","routines.db","economics.db","forecast.db","integrations.db")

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

@contextmanager
def _verified_files(path):
    """Extract only allowed database names into temporary storage and verify."""
    path=Path(path)
    if not path.is_file() or path.stat().st_size>512*1024*1024:
        raise ValueError("Backup is unavailable or exceeds verification size limit")
    with TemporaryDirectory(prefix="argus-verify-") as temp, zipfile.ZipFile(path) as archive:
        members=archive.infolist()
        names=[m.filename for m in members]
        if len(names)!=len(set(names)) or "manifest.json" not in names or not set(names).issubset({"manifest.json",*DATABASES}):
            raise ValueError("Backup contains unexpected or duplicate paths")
        if sum(m.file_size for m in members)>1024*1024*1024 or archive.getinfo("manifest.json").file_size>8192:
            raise ValueError("Backup expanded data exceeds verification limit")
        manifest=json.loads(archive.read("manifest.json"))
        listed=manifest.get("databases")
        if manifest.get("format")!=1 or manifest.get("credentials_included") is not False or not isinstance(listed,list) or not listed or not all(isinstance(n,str) for n in listed) or len(listed)!=len(set(listed)) or set(listed)!=set(names)-{"manifest.json"}:
            raise ValueError("Invalid backup manifest")
        for name in listed:
            candidate=Path(temp)/name
            with archive.open(name) as source,candidate.open("wb") as dest:
                while chunk:=source.read(65536):
                    dest.write(chunk)
            with closing(sqlite3.connect(candidate.as_uri()+"?mode=ro",uri=True)) as db:
                db.execute("PRAGMA trusted_schema=OFF")
                if db.execute("PRAGMA quick_check").fetchone()!=("ok",):
                    raise ValueError("Database failed consistency check")
        yield Path(temp), listed

def verify_backup(path):
    """Verify archive structure and consistency without restoring files."""
    with _verified_files(path) as (_, names):
        return len(names)

def restore_to_new_folder(path,parent,name,approved=False):
    """Export verified databases into a new recovery folder; never replace active data."""
    if approved is not True:
        raise PermissionError("Explicit recovery approval required")
    with _verified_files(path) as (root,names):
        destination=create_folder(parent,name,approved=True)
        # If copying fails, leave the new folder for inspection rather than deleting data.
        for name in names:
            with (root/name).open("rb") as source,(destination/name).open("xb") as target:
                shutil.copyfileobj(source,target,65536)
        return len(names)
