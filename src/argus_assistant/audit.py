"""Bounded local diagnostics viewer. Logs are not a tamper-proof audit trail."""
from pathlib import Path

def recent_activity(root,limit=200):
    if type(limit) is not int or not 1<=limit<=500:
        raise ValueError("Invalid activity limit")
    path=Path(root)/"application.log"
    if not path.is_file():
        return []
    with path.open("rb") as handle:
        size=handle.seek(0,2)
        start=max(0,size-131072)
        handle.seek(start)
        if start:
            handle.readline()
        return handle.read(131072).decode("utf-8",errors="replace").splitlines()[-limit:]
