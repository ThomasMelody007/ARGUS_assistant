"""Session-only notification history. No personal notification text is persisted."""
from collections import deque
from datetime import datetime,timezone


class NotificationCenter:
    def __init__(self, limit=100):
        if not 1<=limit<=1000:
            raise ValueError("Invalid notification limit")
        self._items=deque(maxlen=limit)

    def add(self,message,now=None):
        text=str(message).strip()
        if not text:
            return
        at=now or datetime.now(timezone.utc)
        self._items.appendleft((at.isoformat(),text[:500]))

    def items(self):
        return list(self._items)

    def clear(self):
        self._items.clear()
