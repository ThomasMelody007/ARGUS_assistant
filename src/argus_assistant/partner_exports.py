"""Minimal aggregate adapters for documented existing ARGUS exports."""
from datetime import date,timedelta
import json
import math


def identity_export(data):
    if type(data.get("schema")) is not int or data["schema"]!=1 or data.get("kind")!="argus-inventory-snapshot" or data.get("source")!="Windows":
        raise ValueError("Select a Windows inventory snapshot, not demo or synthetic data.")
    rows=data.get("entries")
    if not isinstance(rows,list) or not 1<=len(rows)<=10000 or not isinstance(data.get("key_id"),str):
        raise ValueError("Invalid inventory snapshot.")
    if any(not isinstance(row,dict) or any(not isinstance(row.get(k),str) for k in ("category","field","token","value")) or
           ("reported" in row and type(row["reported"]) is not bool) for row in rows):
        raise ValueError("Invalid inventory entry.")
    # Inventory fields, not number of physical devices. Never keep identifiers,
    # comparison tokens, key ID, categories or values.
    return {"inventory_entries":len(rows)}


def performance_export(data,as_of):
    if data.get("format")!="ARGUS Performance backup" or type(data.get("version")) is not int or data["version"]!=1:
        raise ValueError("Unsupported fitness backup.")
    storage=data.get("data")
    if not isinstance(storage,dict):raise ValueError("Missing backup data.")
    keys=("argus-workouts-v1","argus-runLogs","argus-rowLogs")
    if not any(k in storage for k in keys):
        raise ValueError("No device-local workout lists in this backup.")
    week=as_of-timedelta(days=as_of.weekday())
    combined=[]
    def number(value):
        if type(value) not in (float,int) or not math.isfinite(value):
            raise ValueError("Invalid workout measure.")
        return float(value)
    def add(day,sport,seconds,km,legacy=False):
        if not isinstance(day,str) or not isinstance(sport,str) or not sport:
            raise ValueError("Invalid workout date or activity.")
        day=date.fromisoformat(day[:10])
        seconds=number(seconds)
        km=number(km)
        if not 0<seconds<=31*86400 or not 0<=km<=10000:
            raise ValueError("Invalid workout duration or distance.")
        if not week<=day<=as_of:return
        entry=(day,sport,seconds,km)
        if legacy and any(day==d and sport==s and abs(seconds-t)<=10 and abs(km-k)<=.05 for d,s,t,k in combined):
            return
        combined.append(entry)
        if len(combined)>10000:raise ValueError("Too many current-week workouts.")
    for key in keys:
        if key not in storage:continue
        if not isinstance(storage[key],str):raise ValueError("Invalid encoded workout list.")
        rows=json.loads(storage[key])
        if not isinstance(rows,list) or len(rows)>10000:raise ValueError("Invalid workout list.")
        for row in rows:
            if not isinstance(row,dict):raise ValueError("Invalid workout record.")
            if key==keys[0]:
                add(row.get("Date"),row.get("Sport"),row.get("seconds"),row.get("km"))
            elif key==keys[1]:
                add(row.get("date"),"Running",row.get("s"),row.get("km"),True)
            else:
                add(row.get("date"),"Rowing",row.get("s"),number(row.get("m"))/1000,True)
    return {"weekly_running_km":round(sum(k for _,s,_,k in combined if s=="Running"),3),
            "weekly_rowing_km":round(sum(k for _,s,_,k in combined if s=="Rowing"),3),
            "sessions":len(combined)}
