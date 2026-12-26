from datetime import datetime, timezone
from .system_monitor import Sampler

BRIEFING_SECTIONS = frozenset(("planner", "timetable", "system", "weather", "unavailable"))

EXTERNAL_SECTIONS = ("Weather", "Email", "News", "Travel", "Banking", "Investments", "Fitness", "Global intelligence")

def build_briefing(planner=None, sampler=None, now=None, weather=None, ledger=None, portfolio=None, timetable=None, sections=None, compact=False):
    sections = BRIEFING_SECTIONS if sections is None else frozenset(sections)
    if not sections.issubset(BRIEFING_SECTIONS):
        raise ValueError("Unknown briefing section")
    limit = 3 if compact else 20
    def capped(items):
        return items[:limit] + ([f"… {len(items)-limit} more; open the relevant page for details."] if len(items)>limit else [])
    now = now or datetime.now().astimezone()
    lines = [f"Daily briefing · {now.strftime('%A, %d %B %Y %H:%M %Z')}"]
    if "planner" not in sections:
        pass
    elif planner is None:
        lines += ["", "Planner: not connected"]
    else:
        try:
            today = now.date()
            events = [row for row in planner.list("event")
                      if row["when"] and datetime.fromisoformat(row["when"]).astimezone(now.tzinfo).date() == today]
            due = planner.due(now)
            lines += ["", "Today's calendar"]
            lines += capped([f"• {datetime.fromisoformat(row['when']).astimezone(now.tzinfo).strftime('%H:%M')} — {row['title']}" for row in events]) or ["No local events today."]
            lines += ["", "Due tasks and assignments"]
            lines += capped([f"• {row.get('module', '') + ' — ' if row.get('module') else ''}{row['title']}" for row in due]) or ["No overdue local tasks or assignments."]
        except Exception:
            lines += ["", "Planner: unavailable (secure storage could not be opened)"]
    if "timetable" in sections and timetable is not None:
        try:
            events=timetable.list(now.weekday())
            lines += ["", "Today’s recurring timetable"]
            lines += capped([f"• {event['start']}–{event['end']} — {event['title']}" for event in events]) or ["No recurring events today."]
        except Exception:
            lines += ["", "Weekly timetable unavailable"]
    if "system" in sections:
        try:
            sample = (sampler or Sampler()).sample()
            lines += ["", f"System: memory {sample.memory_percent:.0f}% used; storage {sample.disk_percent:.0f}% used."]
        except Exception:
            lines += ["", "System: readings unavailable"]
    if "weather" in sections and weather is not None:
        lines += ["", weather.summary()]
    if ledger is not None:
        try:
            amounts=ledger.month(now.strftime("%Y-%m"))
            lines += ["", "Finance · manual records only"]
            lines += [f"{currency}: income {values['income']:,.2f}, gross spending {values['spending']:,.2f}" for currency,values in amounts.items()] or ["No recorded transactions this month."]
        except Exception:
            lines += ["", "Finance: encrypted records unavailable"]
    if portfolio is not None:
        try:
            totals=portfolio.totals()
            lines += ["", "Investments · manually entered prices, not live"]
            lines += [f"{currency}: known value {values['known_value']:,.2f}, P&L {values['known_pnl']:,.2f}, unpriced {values['unpriced']}" for currency,values in totals.items()] or ["No recorded holdings."]
        except Exception:
            lines += ["", "Investments: encrypted records unavailable"]
    if "unavailable" in sections:
        lines += ["", "Not connected or implemented in this build:"]
        lines += [f"• {section}" for section in EXTERNAL_SECTIONS if (section != "Weather" or ("weather" in sections and weather is None)) and (section != "Banking" or ledger is None) and (section != "Investments" or portfolio is None)]
    return "\n".join(lines)

def should_run(now, scheduled_hour, scheduled_minute, last_date):
    return (now.hour, now.minute) >= (scheduled_hour, scheduled_minute) and now.date().isoformat() != last_date
