"""Explicit encrypted local briefing archive."""
from datetime import datetime, timezone
from .memory import MemoryStore


class BriefingHistory:
    def __init__(self, path, credentials, kind="briefing"):
        if kind not in ("briefing", "research"):
            raise ValueError("Unsupported report history type")
        self.kind = kind
        self.store = MemoryStore(path, credentials, key_name=f"{kind}-encryption-key")

    def save(self, text, when=None):
        when = when or datetime.now(timezone.utc)
        if when.tzinfo is None or when.utcoffset() is None:
            raise ValueError("Timestamp must be timezone aware")
        if not text.strip() or len(text) > 20000:
            raise ValueError("Report must be nonempty and no more than 20,000 characters")
        return self.store.save(when.astimezone(timezone.utc).isoformat(), text, self.kind)

    def list(self):
        return self.store.list()

    def remove(self, ident):
        return self.store.delete(ident)
