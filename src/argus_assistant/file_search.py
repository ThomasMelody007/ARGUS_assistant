"""Bounded file/folder name search within a user-selected local directory."""
from dataclasses import dataclass
from pathlib import Path
import os

@dataclass(frozen=True)
class Match:
    relative_path:str
    kind:str
    modified:float

def search_names(root,query,limit=100,scan_limit=25000):
    root=Path(root).resolve(strict=True)
    if not root.is_dir() or not isinstance(query,str) or not query.strip() or len(query)>200:
        raise ValueError("Select a folder and a search term")
    if type(limit) is not int or not 1<=limit<=500 or type(scan_limit) is not int or not 1<=scan_limit<=50000:
        raise ValueError("Invalid search limit")
    terms=query.casefold().split()
    matches=[]
    scanned=0
    truncated=False
    for base,dirs,files in os.walk(root,followlinks=False):
        safe_dirs=[]
        for name in dirs:
            candidate=Path(base)/name
            try:
                if (name.startswith(".") or name.casefold() in ("node_modules",".git","__pycache__",".venv","venv")
                    or candidate.is_symlink() or not candidate.resolve().is_relative_to(root)):
                    continue
                if getattr(candidate,"is_junction",lambda:False)():
                    continue
                safe_dirs.append(name)
            except OSError:
                continue
        dirs[:]=safe_dirs
        for name,kind in [(n,"folder") for n in dirs]+[(n,"file") for n in files if not n.startswith(".")]:
            scanned+=1
            if scanned>scan_limit:
                truncated=True
                break
            if not all(term in name.casefold() for term in terms):
                continue
            path=Path(base)/name
            try:
                if path.is_symlink() or not path.resolve().is_relative_to(root):
                    continue
                matches.append(Match(str(path.relative_to(root)),kind,path.stat().st_mtime))
            except OSError:
                continue
        if truncated:
            break
    matches.sort(key=lambda item:item.modified,reverse=True)
    return matches[:limit],truncated or len(matches)>limit
