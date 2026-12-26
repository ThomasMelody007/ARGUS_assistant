"""Encrypted, explicit daily habit tracking; no external accounts."""
from datetime import date,timedelta
import json
from .memory import MemoryStore

class Habits:
    def __init__(self,path,credentials):
        self.store=MemoryStore(path,credentials,key_name="habits-encryption-key")

    def add(self,name):
        return self.store.save(name,json.dumps({"days":[]}),"habit")

    def list(self,day=None):
        day=day or date.today()
        rows=[]
        for record in self.store.list():
            days=set(json.loads(record["content"])["days"])
            # A habit remains on streak if yesterday was done and today is not yet done.
            start=day if day.isoformat() in days else day-timedelta(days=1)
            streak=0
            while start.isoformat() in days:
                streak+=1
                start-=timedelta(days=1)
            weekly=sum((day-timedelta(days=i)).isoformat() in days for i in range(7))
            rows.append({"id":record["id"],"name":record["title"],"today":day.isoformat() in days,"streak":streak,"last7":weekly,"days":sorted(days)})
        return rows

    def toggle(self,ident,day=None):
        day=day or date.today()
        row=next((r for r in self.list(day) if r["id"]==ident),None)
        if row is None:
            raise ValueError("Habit unavailable")
        days=set(row["days"])
        key=day.isoformat()
        if key in days:
            days.remove(key)
        else:
            days.add(key)
        self.store.save(row["name"],json.dumps({"days":sorted(days)}),"habit",ident)

    def remove(self,ident):
        return self.store.delete(ident)
