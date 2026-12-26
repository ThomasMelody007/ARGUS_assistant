"""User-managed encrypted personal goals; progress is never inferred."""
from datetime import date
import json
from .memory import MemoryStore


class Goals:
    def __init__(self, path, credentials):
        self.store = MemoryStore(path, credentials, key_name="goals-encryption-key")

    def save(self, title, target=None, notes="", progress=0, ident=None):
        if not isinstance(progress, int) or isinstance(progress, bool) or not 0 <= progress <= 100:
            raise ValueError("Progress must be a whole percentage from 0 to 100")
        if target is not None and type(target) is not date:
            raise ValueError("Target must be a calendar date")
        if len(notes) > 4000:
            raise ValueError("Notes must be at most 4,000 characters")
        payload = {"target": target.isoformat() if target else None, "notes": notes, "progress": progress}
        return self.store.save(title, json.dumps(payload), "goal", ident)

    def list(self, today=None):
        today = today or date.today()
        rows = []
        for item in self.store.list():
            data = json.loads(item["content"])
            target = date.fromisoformat(data["target"]) if data["target"] else None
            status = "Complete" if data["progress"] == 100 else "Overdue" if target and target < today else "In progress"
            rows.append({"id": item["id"], "title": item["title"], **data, "status": status})
        return sorted(rows, key=lambda r: (r["progress"] == 100, r["target"] is None, r["target"] or "", r["title"].casefold()))

    def remove(self, ident):
        return self.store.delete(ident)
