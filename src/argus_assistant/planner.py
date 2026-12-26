from datetime import datetime, timezone, timedelta
import json
from .memory import MemoryStore

class Planner:
    def __init__(self, path, credentials):
        self.store = MemoryStore(path, credentials, key_name="planner-encryption-key")

    def add(self, kind, title, when=None, notes="", module=""):
        if kind not in ("task", "event", "note", "assignment"):
            raise ValueError("Invalid planner category")
        if kind in ("event", "assignment") and when is None:
            raise ValueError("Events and assignments require a date and time")
        if kind == "assignment":
            module = module.strip()
            if not module or len(module) > 120:
                raise ValueError("Assignments require a module name of up to 120 characters")
        if when is not None and (when.tzinfo is None or when.utcoffset() is None):
            raise ValueError("Datetime must include the time zone")
        payload = {"when": when.astimezone(timezone.utc).isoformat() if when else None, "notes": notes, "done": False}
        if kind == "assignment":
            payload["module"] = module
        return self.store.save(title, json.dumps(payload), kind)

    def list(self, kind=None):
        items = []
        for record in self.store.list():
            if kind is not None and record["category"] != kind:
                continue
            payload = json.loads(record["content"])
            items.append({"id": record["id"], "kind": record["category"], "title": record["title"], **payload})
        return sorted(items, key=lambda item: (item["done"], item["when"] is None, item["when"] or "", item["title"].casefold()))

    def set_done(self, ident, done=True, now=None):
        item = next((row for row in self.list() if row["kind"] in ("task", "assignment") and row["id"] == ident), None)
        if item is None:
            raise ValueError("Task not found")
        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Completion timestamp must be timezone aware")
        completed = (item.get("completed_at") if item["done"] else now.astimezone(timezone.utc).isoformat()) if done else None
        payload = {"when": item["when"], "notes": item["notes"], "done": bool(done), "completed_at": completed}
        if item["kind"] == "assignment":
            payload["module"] = item["module"]
        self.store.save(item["title"], json.dumps(payload), item["kind"], ident)

    def remove(self, ident):
        return self.store.delete(ident)

    def due(self, now=None):
        now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        return [item for item in self.list() if item["kind"] in ("task", "assignment") and not item["done"] and item["when"] and datetime.fromisoformat(item["when"]) <= now]

    def upcoming(self, now=None, days=7):
        if type(days) is not int or not 1 <= days <= 30:
            raise ValueError("Invalid upcoming deadline period")
        now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        end = now + timedelta(days=days)
        return [item for item in self.list() if item["kind"] in ("task", "assignment") and not item["done"] and item["when"] and now < datetime.fromisoformat(item["when"]) <= end]
