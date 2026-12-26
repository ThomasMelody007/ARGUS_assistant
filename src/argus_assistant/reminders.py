"""Session-scoped notification deduplication for approved local tasks."""
class ReminderTracker:
    def __init__(self):
        self.seen=set()

    def check(self,planner,now=None):
        due=planner.due(now)
        ids={row["id"] for row in due}
        new=ids-self.seen
        self.seen=ids
        return len(new)
