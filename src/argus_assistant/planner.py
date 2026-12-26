from datetime import datetime, timezone
import json
from .memory import MemoryStore

class Planner:
    def __init__(self, path, credentials):
        self.store = MemoryStore(path, credentials, key_name="planner-encryption-key")

    def add(self, kind, title, when=None, notes=""):
        if kind not in ("task", "event", "note"):
            raise ValueError("Invalid planner category")
        if kind == "event" and when is None:
            raise ValueError("Events require a date and time")
        if when is not None and (when.tzinfo is None or when.utcoffset() is None):
            raise ValueError("Datetime must include the time zone")
        payload = {"when": when.astimezone(timezone.utc).isoformat() if when else None, "notes": notes, "done": False}
        return self.store.save(title, json.dumps(payload), kind)

    def list(self, kind=None):
        items = []
        for record in self.store.list():
            if kind is not None and record["category"] != kind:
                continue
            payload = json.loads(record["content"])
            items.append({"id": record["id"], "kind": record["category"], "title": record["title"], **payload})
        return sorted(items, key=lambda item: (item["done"], item["when"] is None, item["when"] or "", item["title"].casefold()))

    def set_done(self, ident, done=True):
        item = next((row for row in self.list("task") if row["id"] == ident), None)
        if item is None:
            raise ValueError("Task not found")
        payload = {"when": item["when"], "notes": item["notes"], "done": bool(done)}
        self.store.save(item["title"], json.dumps(payload), "task", ident)

    def remove(self, ident):
        return self.store.delete(ident)

    def due(self, now=None):
        now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        return [item for item in self.list("task") if not item["done"] and item["when"] and datetime.fromisoformat(item["when"]) <= now]
