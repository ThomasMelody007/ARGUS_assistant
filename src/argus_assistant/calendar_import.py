"""Import explicitly selected iCalendar timed events and bounded supported recurrence."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json
from .calendar_recurrence import aware,expand

def import_ics(planner,path,now=None):
    from icalendar import Calendar
    path=Path(path)
    with path.open("rb") as stream:
        raw=stream.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:
        raise ValueError("Calendar file exceeds 2 MiB")
    calendar=Calendar.from_ical(raw)
    events=calendar.walk("VEVENT")
    if len(events)>2000:
        raise ValueError("Calendar contains too many events")
    now=now or datetime.now(timezone.utc)
    if not aware(now):raise ValueError("Import time requires timezone")
    # Unsupported changed/cancelled recurrence instances must not create stale series.
    unsupported_series={str(event.get("UID","")).strip() for event in events if "RECURRENCE-ID" in event or "RDATE" in event}
    prepared=[]
    skipped=0
    for event in events:
        try:
            if str(event.get("UID","")).strip() in unsupported_series or str(event.get("STATUS","")).upper()=="CANCELLED":
                raise ValueError("Cancelled or unsupported recurrence series")
            when=event.decoded("DTSTART")
            if not aware(when):
                raise ValueError("Only timezone-aware timed events are imported")
            uid=str(event.get("UID","")).strip()
            title=str(event.get("SUMMARY","")).strip()
            if not uid or not title or len(title)>200:
                raise ValueError("Missing event identity or title")
            occurrences=[when]
            if "RRULE" in event:
                ex=event.get("EXDATE",[])
                if not isinstance(ex,list):ex=[ex]
                excluded=[value.dt for item in ex for value in item.dts]
                occurrences=expand(when,event["RRULE"],excluded,now)
            elif "EXDATE" in event:
                raise ValueError("EXDATE without recurrence")
            if not occurrences:
                raise ValueError("No supported upcoming occurrences")
            notes=str(event.get("DESCRIPTION",""))[:4000]
            location=str(event.get("LOCATION",""))[:500]
            if location:
                notes="Location: "+location+"\n"+notes
            duration=None
            if "DTEND" in event:
                end=event.decoded("DTEND")
                if aware(end):
                    duration=end.astimezone(timezone.utc)-when.astimezone(timezone.utc)
                    if duration.total_seconds()<0:
                        raise ValueError("Event end precedes start")
            series=[]
            for occurrence in occurrences:
                utc=occurrence.astimezone(timezone.utc)
                stamp=utc.isoformat()
                identity=hashlib.sha256((uid+"\n"+stamp).encode("utf-8")).hexdigest()
                detail=notes
                if duration is not None:
                    detail="Ends: "+(utc+duration).isoformat()+"\n"+detail
                series.append((title,json.dumps({"when":stamp,"notes":detail,"done":False,"import_key":identity}),"event"))
            prepared.extend(series)
        except Exception:
            skipped+=1
        if len(prepared)>2000:
            raise ValueError("Expanded calendar exceeds 2,000 events")
    def key(row):
        if row["category"]!="event":
            return None
        return json.loads(row["content"]).get("import_key")
    added,duplicates=planner.store.insert_batch(prepared,key)
    return added,duplicates,skipped
