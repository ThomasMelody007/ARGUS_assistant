"""Local recurring weekly timetable, stored as encrypted wall-clock times."""
from datetime import datetime,time,timedelta
import json
from .memory import MemoryStore

class Timetable:
    def __init__(self,path,credentials):
        self.store=MemoryStore(path,credentials,key_name="timetable-encryption-key")

    def add(self,title,weekday,start,end,location=""):
        if type(weekday) is not int or not 0<=weekday<=6:
            raise ValueError("Invalid weekday")
        start,end=time.fromisoformat(start),time.fromisoformat(end)
        if start.tzinfo or end.tzinfo or start>=end or start.second or end.second or start.microsecond or end.microsecond:
            raise ValueError("Enter same-day local HH:MM start and end times")
        return self.store.save(title,json.dumps({"weekday":weekday,"start":start.isoformat(timespec="minutes"),"end":end.isoformat(timespec="minutes"),"location":location.strip()}),"weekly")

    def list(self,weekday=None):
        rows=[{"id":r["id"],"title":r["title"],**json.loads(r["content"])} for r in self.store.list() if r["category"]=="weekly"]
        return sorted((r for r in rows if weekday is None or r["weekday"]==weekday),key=lambda r:(r["weekday"],r["start"],r["title"]))

    def remove(self,ident):
        return self.store.delete(ident)
