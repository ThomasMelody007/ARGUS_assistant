"""Explicit approved local file actions; no deletion or overwrite."""
from pathlib import Path
import os
import stat
from .security import authorize, Request, Risk

MAX_COPY=256*1024*1024


def _approved(action, approved):
    if not authorize(Request(action,Risk.SENSITIVE),approved):
        raise PermissionError('Explicit file action approval required')


def _regular_path(path, directory=False):
    path=Path(path).absolute()
    if path.drive.startswith("\\\\") or any(":" in part for part in path.parts[1:]):
        raise ValueError("Network/alternate-stream paths are not supported")
    # Deny symbolic links and Windows reparse points along the chosen path.
    for component in (*reversed(path.parents),path):
        details=component.lstat()
        if stat.S_ISLNK(details.st_mode) or getattr(details,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024):
            raise ValueError('Symbolic links and reparse paths are not supported')
    if (directory and not path.is_dir()) or (not directory and not path.is_file()):
        raise ValueError('Select a regular file or folder')
    return path


def copy_file(source, destination_folder, approved=False):
    _approved('Copy file without overwrite',approved)
    source=_regular_path(source)
    folder=_regular_path(destination_folder,True)
    target=folder/source.name
    initial=source.stat()
    if initial.st_size>MAX_COPY:
        raise ValueError('File exceeds 256 MiB copy limit')
    created=None
    try:
        with source.open('rb') as src:
            opened=os.fstat(src.fileno())
            if not stat.S_ISREG(opened.st_mode) or (opened.st_dev,opened.st_ino)!=(initial.st_dev,initial.st_ino):
                raise ValueError('Source changed before copy')
            with target.open('xb') as dst:
                created=os.fstat(dst.fileno())
                count=0
                while chunk:=src.read(1024*1024):
                    count+=len(chunk)
                    if count>MAX_COPY or count>initial.st_size:
                        raise ValueError('Source grew during copy')
                    dst.write(chunk)
                final=os.fstat(src.fileno())
                if count!=initial.st_size or final.st_mtime_ns!=initial.st_mtime_ns or final.st_size!=initial.st_size:
                    raise ValueError('Source changed during copy')
        return target
    except Exception:
        if created is not None:
            try:
                current=target.lstat()
                if (current.st_dev,current.st_ino)==(created.st_dev,created.st_ino):
                    target.unlink()
            except OSError:
                pass
        raise


def create_folder(parent,name,approved=False):
    _approved('Create folder without overwrite',approved)
    parent=_regular_path(parent,True)
    if not isinstance(name,str) or not name.strip() or name!=name.strip() or name in ('.','..') or len(name)>100 or any(c in name for c in '/\\:<>"|?*\x00') or name.endswith('.'):
        raise ValueError('Enter a valid single folder name')
    stem=name.split('.')[0].upper()
    if stem in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))} or any(ord(c)<32 for c in name):
        raise ValueError('Reserved or invalid folder name')
    path=parent/name
    path.mkdir(exist_ok=False)
    return path


def _move_windows(source,target):
    """Move on Windows only; os.rename refuses existing destinations on Windows."""
    if os.name!="nt":
        raise RuntimeError("Move and rename are supported only on Windows.")
    if os.path.lexists(target):
        raise FileExistsError("Destination already exists.")
    if source.stat().st_dev!=target.parent.stat().st_dev:
        raise ValueError("Cross-volume moves are not supported; use Copy instead.")
    os.rename(source,target)
    return target


def move_file(source,destination_folder,approved=False):
    _approved("Move a selected file without overwrite",approved)
    source=_regular_path(source)
    folder=_regular_path(destination_folder,True)
    return _move_windows(source,folder/source.name)


def rename_file(source,new_name,approved=False):
    _approved("Rename a selected file without overwrite",approved)
    source=_regular_path(source)
    if not isinstance(new_name,str) or not new_name.strip() or new_name!=new_name.strip() or new_name in (".","..") or len(new_name)>200 or any(c in new_name for c in '/\\:<>"|?*\x00') or new_name.endswith("."):
        raise ValueError("Enter a valid single filename.")
    stem=new_name.split(".")[0].rstrip().upper()
    if stem in {"CON","PRN","AUX","NUL","CONIN$","CONOUT$",*(f"COM{i}" for i in "123456789¹²³"),*(f"LPT{i}" for i in "123456789¹²³")} or any(ord(c)<32 for c in new_name):
        raise ValueError("Reserved or invalid filename.")
    return _move_windows(source,source.parent/new_name)
