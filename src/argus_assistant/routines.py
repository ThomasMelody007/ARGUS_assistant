"""Encrypted one-off alarms and weekly wall-clock routines, with atomic due claims."""
from datetime import datetime,timezone
import json
from .memory import MemoryStore

class Routines:
    def __init__(self,path,credentials):
        self.store=MemoryStore(path,credentials,key_name="routines-encryption-key")

    def add_once(self,title,when):
        if not isinstance(when,datetime) or when.tzinfo is None or when.utcoffset() is None:
            raise ValueError("Select an alarm date and time including the timezone.")
        return self.store.save(title,json.dumps({"kind":"once","when":when.astimezone(timezone.utc).isoformat(),"last_fired":None}),"routine")

    def add_weekly(self,title,hour,minute,weekdays):
        if type(hour) is not int or type(minute) is not int or not 0<=hour<=23 or not 0<=minute<=59:
            raise ValueError("Choose a valid local time.")
        if not isinstance(weekdays,(list,tuple,set)) or not weekdays or any(type(day) is not int or not 0<=day<=6 for day in weekdays):
            raise ValueError("Choose at least one weekday.")
        return self.store.save(title,json.dumps({"kind":"weekly","hour":hour,"minute":minute,"weekdays":sorted(set(weekdays)),"last_fired":None}),"routine")

    def list(self):
        return [{"id":row["id"],"title":row["title"],**json.loads(row["content"])}
                for row in self.store.list() if row["category"]=="routine"]

    def remove(self,ident):
        return self.store.delete(ident)

    @staticmethod
    def _due(item,now):
        previous=item["last_fired"]
        if item["kind"]=="once":
            return previous is None and datetime.fromisoformat(item["when"])<=now.astimezone(timezone.utc)
        today=now.date().isoformat()
        minutes=now.hour*60+now.minute
        scheduled=item["hour"]*60+item["minute"]
        # Recurring wall-clock schedules follow the current Windows local time.
        # Missed recurring occurrences are not replayed after the 15-minute window.
        return (now.weekday() in item["weekdays"] and (previous is None or previous<today)
                and scheduled<=minutes<scheduled+15)

    def claim_due(self,now=None):
        now=now or datetime.now().astimezone()
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Scheduler requires timezone-aware time.")
        count=0
        # Single transaction prevents duplicate notifications even across app instances.
        with self.store.session() as (db,cipher):
            for (blob,) in db.execute("SELECT ciphertext FROM memories").fetchall():
                record=self.store._decode(cipher,blob)
                if record["category"]!="routine":
                    continue
                item=json.loads(record["content"])
                if not self._due(item,now):
                    continue
                item["last_fired"]=now.astimezone(timezone.utc).isoformat() if item["kind"]=="once" else now.date().isoformat()
                record["content"]=json.dumps(item)
                record["updated"]=now.astimezone(timezone.utc).isoformat()
                db.execute("UPDATE memories SET ciphertext=? WHERE id=?",(self.store._encode(cipher,record),record["id"]))
                count+=1
        return count
