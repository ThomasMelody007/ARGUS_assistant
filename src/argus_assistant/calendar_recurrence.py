"""Bounded daily/weekly timed iCalendar recurrence expansion."""
from datetime import datetime,timedelta,timezone

DAYS=("MO","TU","WE","TH","FR","SA","SU")

def aware(value):
    return isinstance(value,datetime) and value.tzinfo is not None and value.utcoffset() is not None

def _one(rule,key,default=None):
    values=rule.get(key)
    if values is None:return default
    if not isinstance(values,(list,tuple)) or len(values)!=1:
        raise ValueError("Invalid recurrence parameter")
    return values[0]

def expand(start,rule,excluded,now,days=90):
    """Return upcoming instances, respecting COUNT, UTC UNTIL and EXDATE.

    Limited to daily/weekly rules over a bounded calendar-date range.
    Other rule shapes are rejected, not approximated.
    """
    if not aware(start) or not aware(now) or type(days) is not int or not 1<=days<=180:
        raise ValueError("Invalid recurrence window")
    if set(rule)-{"FREQ","INTERVAL","COUNT","UNTIL","BYDAY","WKST"}:
        raise ValueError("Unsupported recurrence parameter")
    freq=str(_one(rule,"FREQ","")).upper()
    if freq not in ("DAILY","WEEKLY") or str(_one(rule,"WKST","MO")).upper()!="MO":
        raise ValueError("Only daily and Monday-based weekly recurrence supported")
    interval=int(_one(rule,"INTERVAL",1))
    count=_one(rule,"COUNT")
    count=int(count) if count is not None else None
    until=_one(rule,"UNTIL")
    if not 1<=interval<=365 or (count is not None and not 1<=count<=100000) or (count is not None and until is not None):
        raise ValueError("Invalid recurrence interval or termination")
    if until is not None and not aware(until):
        raise ValueError("Timed recurrence UNTIL must include a timezone")
    byday=rule.get("BYDAY")
    if byday is not None:
        if freq!="WEEKLY" or not byday or any(str(x).upper() not in DAYS for x in byday):
            raise ValueError("Unsupported BYDAY rule")
        weekdays={DAYS.index(str(x).upper()) for x in byday}
        if start.weekday() not in weekdays:
            raise ValueError("Start is outside recurring weekdays")
    else:
        weekdays={start.weekday()}
    exceptions=set()
    for value in excluded:
        if not aware(value):
            raise ValueError("Unsupported EXDATE")
        exceptions.add(value.astimezone(timezone.utc))
    begin=now.astimezone(timezone.utc)
    end=begin+timedelta(days=days)
    last_day=end.astimezone(start.tzinfo).date()
    n=(last_day-start.date()).days
    if n<0:return []
    if n>366*20:
        raise ValueError("Recurrence begins too long ago for bounded expansion")
    first_week=start.date()-timedelta(days=start.weekday())
    result=[]
    seen=0
    for offset in range(n+1):
        day=start.date()+timedelta(days=offset)
        if freq=="DAILY":
            if offset%interval:continue
        elif ((day-first_week).days//7)%interval or day.weekday() not in weekdays:
            continue
        occurrence=datetime.combine(day,start.timetz())
        if offset==0:occurrence=start
        utc=occurrence.astimezone(timezone.utc)
        if utc.astimezone(start.tzinfo).replace(tzinfo=None)!=occurrence.replace(tzinfo=None):
            continue # nonexistent DST wall time
        if until is not None and utc>until.astimezone(timezone.utc):break
        seen+=1
        if count is not None and seen>count:break
        if begin<=utc<end and utc not in exceptions:
            result.append(occurrence)
    return result
