"""Explicit local dashboard snapshot derived from recorded agenda and tasks."""
from datetime import datetime
from .planner import event_on_date,event_time_label


def today_snapshot(planner,timetable,habits,now=None):
    now=now or datetime.now().astimezone()
    rows=planner.list()
    events=[(event_time_label(r,now),r["title"]) for r in rows
            if r["kind"]=="event" and event_on_date(r,now)]
    events.extend((r["start"],r["title"]) for r in timetable.list(now.weekday()))
    events.sort(key=lambda x:(x[0]!="All day",x[0],x[1]))
    tasks=[r for r in rows if r["kind"] in ("task","assignment") and not r["done"]]
    due=sum(bool(r["when"] and datetime.fromisoformat(r["when"])<=now) for r in tasks)
    habit_rows=habits.list(now.date())
    return {"day":now.date().isoformat(),"events":events[:5],"event_count":len(events),
            "due":due,"open":len(tasks),"habits_done":sum(bool(r["today"]) for r in habit_rows),
            "habits_total":len(habit_rows)}
