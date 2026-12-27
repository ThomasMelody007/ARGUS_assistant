"""Bounded daily/weekly/monthly/yearly timed iCalendar recurrence expansion."""
from datetime import date,datetime,time,timedelta,timezone
from calendar import monthrange
import re

DAYS=("MO","TU","WE","TH","FR","SA","SU")

def aware(value):
    return isinstance(value,datetime) and value.tzinfo is not None and value.utcoffset() is not None

def _one(rule,key,default=None):
    values=rule.get(key)
    if values is None:return default
    if not isinstance(values,(list,tuple)) or len(values)!=1:
        raise ValueError("Invalid recurrence parameter")
    return values[0]

def _matches_monthday(day,monthdays):
    last=monthrange(day.year,day.month)[1]
    return day.day in monthdays or (day.day-last-1) in monthdays


def _monthly_weekdays(values):
    if not isinstance(values,(tuple,list)) or not values or len(values)>35:
        raise ValueError("Invalid monthly BYDAY")
    rules=set()
    for value in values:
        match=re.fullmatch(r"([+-]?[1-5])?(MO|TU|WE|TH|FR|SA|SU)",str(value).upper())
        if not match:raise ValueError("Unsupported monthly weekday ordinal")
        rules.add((int(match[1]) if match[1] else None,DAYS.index(match[2])))
    return rules


def _matches_month_weekday(day,rules):
    last=monthrange(day.year,day.month)[1]
    positive=(day.day-1)//7+1
    negative=-((last-day.day)//7+1)
    return any(day.weekday()==weekday and ordinal in (None,positive,negative) for ordinal,weekday in rules)


def expand(start,rule,excluded,now,days=90):
    """Return upcoming instances, respecting COUNT, UTC UNTIL and EXDATE.

    Limited to daily/weekly, date-based monthly/yearly and monthly weekday rules over a bounded calendar-date range.
    Other rule shapes are rejected, not approximated.
    """
    if not aware(start) or not aware(now) or type(days) is not int or not 1<=days<=180:
        raise ValueError("Invalid recurrence window")
    if set(rule)-{"FREQ","INTERVAL","COUNT","UNTIL","BYDAY","WKST","BYMONTHDAY"}:
        raise ValueError("Unsupported recurrence parameter")
    freq=str(_one(rule,"FREQ","")).upper()
    if freq not in ("DAILY","WEEKLY","MONTHLY","YEARLY") or str(_one(rule,"WKST","MO")).upper()!="MO":
        raise ValueError("Unsupported frequency or week start")
    interval=int(_one(rule,"INTERVAL",1))
    count=_one(rule,"COUNT")
    count=int(count) if count is not None else None
    until=_one(rule,"UNTIL")
    if not 1<=interval<=365 or (count is not None and not 1<=count<=100000) or (count is not None and until is not None):
        raise ValueError("Invalid recurrence interval or termination")
    if until is not None and not aware(until):
        raise ValueError("Timed recurrence UNTIL must include a timezone")
    byday=rule.get("BYDAY")
    monthly_weekdays=None
    weekdays={start.weekday()}
    if byday is not None:
        if freq=="MONTHLY":
            monthly_weekdays=_monthly_weekdays(byday)
            if not _matches_month_weekday(start.date(),monthly_weekdays):
                raise ValueError("Start is outside recurring monthly weekdays")
        elif freq=="WEEKLY" and isinstance(byday,(list,tuple)) and byday and all(str(x).upper() in DAYS for x in byday):
            weekdays={DAYS.index(str(x).upper()) for x in byday}
            if start.weekday() not in weekdays:
                raise ValueError("Start is outside recurring weekdays")
        else:raise ValueError("Unsupported BYDAY rule")
    monthdays=rule.get("BYMONTHDAY")
    if monthdays is not None and monthly_weekdays is not None:
        raise ValueError("Combined monthly BYDAY/BYMONTHDAY not supported")
    if monthdays is not None:
        if freq!="MONTHLY" or not isinstance(monthdays,(list,tuple)) or not monthdays:
            raise ValueError("Unsupported BYMONTHDAY rule")
        # iCalendar parser provides integer-like values, not arbitrary text.
        try:monthdays={int(value) for value in monthdays}
        except (ValueError,TypeError):raise ValueError("Invalid month day")
        if any(not -31<=value<=31 or value==0 for value in monthdays):
            raise ValueError("Invalid month day")
        if not _matches_monthday(start.date(),monthdays):
            raise ValueError("Start is outside recurring month days")
    else:
        monthdays={start.day}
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
        elif freq=="WEEKLY":
            if ((day-first_week).days//7)%interval or day.weekday() not in weekdays:continue
        elif freq=="MONTHLY":
            months=(day.year-start.year)*12+day.month-start.month
            if months%interval:continue
            if monthly_weekdays is not None:
                if not _matches_month_weekday(day,monthly_weekdays):continue
            elif not _matches_monthday(day,monthdays):continue
        else:
            if (day.year-start.year)%interval or (day.month,day.day)!=(start.month,start.day):continue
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


def expand_dates(start,rule,excluded,as_of,days=90):
    """Expand date-only recurrence without assigning a timezone to any saved event.

    Synthetic UTC midnight is used solely as a DST-free internal date ordinal.
    Results and UNTIL/EXDATE retain calendar-date semantics.
    """
    if type(start) is not date or type(as_of) is not date or any(type(v) is not date for v in excluded):
        raise ValueError("All-day recurrence requires calendar dates")
    def ordinal(day):return datetime.combine(day,time.min,timezone.utc)
    converted=dict(rule)
    until=_one(rule,"UNTIL")
    if until is not None:
        if type(until) is not date:raise ValueError("All-day UNTIL must be a date")
        converted["UNTIL"]=[ordinal(until)]
    return [instant.date() for instant in expand(ordinal(start),converted,[ordinal(v) for v in excluded],ordinal(as_of),days)]
