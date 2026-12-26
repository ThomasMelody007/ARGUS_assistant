"""Read-only bounded discovery of document paths within an approved directory."""
from pathlib import Path
import os

SUPPORTED = {'.txt','.md','.csv','.log','.pdf','.docx','.xlsx'}


def discover(root, limit=200, scan_limit=25000):
    root=Path(root).resolve(strict=True)
    if not root.is_dir() or type(limit) is not int or not 1<=limit<=500 or type(scan_limit) is not int or not 1<=scan_limit<=50000:
        raise ValueError('Invalid document discovery folder or limit')
    discovered=[]
    scanned=0
    limited=False
    def safe(path):
        try:
            return not path.is_symlink() and not getattr(path,'is_junction',lambda:False)() and path.resolve(strict=True).is_relative_to(root)
        except OSError:
            return False
    for base,dirs,files in os.walk(root,followlinks=False):
        safe_dirs=[]
        for name in sorted(dirs):
            scanned+=1
            if scanned>scan_limit:
                limited=True
                break
            if name.startswith('.') or name.casefold() in {'node_modules','venv','__pycache__'}:
                continue
            if safe(Path(base)/name): safe_dirs.append(name)
        dirs[:]=safe_dirs
        if limited: break
        for name in sorted(files):
            scanned+=1
            if scanned>scan_limit:
                limited=True
                break
            path=Path(base)/name
            if name.startswith('.') or path.suffix.casefold() not in SUPPORTED or not safe(path):
                continue
            try:
                stat=path.stat()
                if path.is_file():
                    discovered.append((path.relative_to(root).as_posix(),stat.st_mtime))
            except OSError:
                continue
        if limited: break
    discovered.sort(key=lambda p:(-p[1],p[0].casefold()))
    return discovered[:limit], limited or len(discovered)>limit
