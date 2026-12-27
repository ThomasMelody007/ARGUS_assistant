"""Import explicitly selected timed and all-day calendar events."""
from datetime import date,datetime,timezone,timedelta
from pathlib import Path
import hashlib,json
from .calendar_recurrence import aware,expand,expand_dates
from .planner import all_day_payload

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
            uid=str(event.get("UID","")).strip()
            title=str(event.get("SUMMARY","")).strip()
            if not uid or not title or len(title)>200:
                raise ValueError("Missing event identity or title")
            notes=str(event.get("DESCRIPTION",""))[:4000]
            location=str(event.get("LOCATION",""))[:500]
            if location:notes="Location: "+location+"\n"+notes
            if type(when) is date:
                if "DTEND" in event and "DURATION" in event:
                    raise ValueError("Conflicting all-day event end.")
                end=event.decoded("DTEND") if "DTEND" in event else None
                if "DTEND" in event and type(end) is not date:
                    raise ValueError("All-day DTEND must be a date.")
                if "DURATION" in event:
                    duration=event.decoded("DURATION")
                    if not isinstance(duration,timedelta) or duration.seconds or duration.microseconds or duration.days<1:
                        raise ValueError("All-day duration must be positive whole days.")
                    end=when+duration
                original=all_day_payload(when,end,notes)
                duration=date.fromisoformat(original["all_day_end"])-when
                occurrences=[when]
                if "RRULE" in event:
                    ex=event.get("EXDATE",[])
                    if not isinstance(ex,list):ex=[ex]
                    excluded=[value.dt for item in ex for value in item.dts]
                    occurrences=expand_dates(when,event["RRULE"],excluded,now.date())
                elif "EXDATE" in event:
                    raise ValueError("EXDATE without recurrence")
                if not occurrences:raise ValueError("No supported upcoming occurrences")
                series=[]
                for occurrence in occurrences:
                    payload=all_day_payload(occurrence,occurrence+duration,notes)
                    payload["import_key"]=hashlib.sha256((uid+"\ndate:"+occurrence.isoformat()).encode("utf-8")).hexdigest()
                    series.append((title,json.dumps(payload),"event"))
                if len(prepared)+len(series)>2000:raise OverflowError("Expanded calendar exceeds 2,000 events")
                prepared.extend(series)
                continue
            if not aware(when):
                raise ValueError("Timed events must include a timezone.")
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
            duration=None
            if "DTEND" in event and "DURATION" in event:
                raise ValueError("Conflicting timed event end")
            if "DTEND" in event:
                end=event.decoded("DTEND")
                if not aware(end):raise ValueError("Timed DTEND must include timezone")
                duration=end.astimezone(timezone.utc)-when.astimezone(timezone.utc)
            elif "DURATION" in event:
                duration=event.decoded("DURATION")
                if not isinstance(duration,timedelta):raise ValueError("Invalid timed duration")
                # RFC 5545 nominal day/week durations depend on DST. Only
                # fixed sub-day durations are accepted rather than guessed.
                if duration.days:raise ValueError("Nominal day/week timed duration unsupported")
            if duration is not None and duration.total_seconds()<=0:
                raise ValueError("Event end must follow start")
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
        except OverflowError:
            raise ValueError("Expanded calendar exceeds 2,000 events")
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
