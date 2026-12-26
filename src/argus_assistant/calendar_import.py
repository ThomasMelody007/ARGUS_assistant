"""Import explicitly selected iCalendar timed, non-recurring events."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json

def import_ics(planner,path):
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
    prepared=[]
    skipped=0
    for event in events:
        try:
            if any(key in event for key in ("RRULE","RDATE","EXDATE","RECURRENCE-ID")) or str(event.get("STATUS","")).upper()=="CANCELLED":
                raise ValueError("Recurring or cancelled event")
            when=event.decoded("DTSTART")
            if not isinstance(when,datetime) or when.tzinfo is None or when.utcoffset() is None:
                raise ValueError("Only timezone-aware timed events are imported")
            uid=str(event.get("UID","")).strip()
            title=str(event.get("SUMMARY","")).strip()
            if not uid or not title or len(title)>200:
                raise ValueError("Missing event identity or title")
            stamp=when.astimezone(timezone.utc).isoformat()
            identity=hashlib.sha256((uid+"\n"+stamp).encode("utf-8")).hexdigest()
            notes=str(event.get("DESCRIPTION",""))[:4000]
            location=str(event.get("LOCATION",""))[:500]
            if location:
                notes="Location: "+location+"\n"+notes
            if "DTEND" in event:
                end=event.decoded("DTEND")
                if isinstance(end,datetime) and end.tzinfo is not None:
                    notes="Ends: "+end.astimezone(timezone.utc).isoformat()+"\n"+notes
            prepared.append((title,json.dumps({"when":stamp,"notes":notes,"done":False,"import_key":identity}),"event"))
        except Exception:
            skipped+=1
    def key(row):
        if row["category"]!="event":
            return None
        return json.loads(row["content"]).get("import_key")
    added,duplicates=planner.store.insert_batch(prepared,key)
    return added,duplicates,skipped
