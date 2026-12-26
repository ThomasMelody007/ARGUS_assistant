from datetime import datetime, timezone
from .system_monitor import Sampler

EXTERNAL_SECTIONS = ("Weather", "Email", "News", "Travel", "Banking", "Investments", "Fitness", "Global intelligence")

def build_briefing(planner=None, sampler=None, now=None, weather=None):
    now = now or datetime.now().astimezone()
    lines = [f"Daily briefing · {now.strftime('%A, %d %B %Y %H:%M %Z')}"]
    if planner is None:
        lines += ["", "Planner: not connected"]
    else:
        try:
            today = now.date()
            events = [row for row in planner.list("event")
                      if row["when"] and datetime.fromisoformat(row["when"]).astimezone(now.tzinfo).date() == today]
            due = planner.due(now)
            lines += ["", "Today's calendar"]
            lines += [f"• {datetime.fromisoformat(row['when']).astimezone(now.tzinfo).strftime('%H:%M')} — {row['title']}" for row in events] or ["No local events today."]
            lines += ["", "Due tasks"]
            lines += [f"• {row['title']}" for row in due] or ["No overdue local tasks."]
        except Exception:
            lines += ["", "Planner: unavailable (secure storage could not be opened)"]
    try:
        sample = (sampler or Sampler()).sample()
        lines += ["", f"System: memory {sample.memory_percent:.0f}% used; storage {sample.disk_percent:.0f}% used."]
    except Exception:
        lines += ["", "System: readings unavailable"]
    if weather is not None:
        lines += ["", weather.summary()]
    lines += ["", "Not connected or implemented in this build:"]
    lines += [f"• {section}" for section in EXTERNAL_SECTIONS if section != "Weather" or weather is None]
    return "\n".join(lines)

def should_run(now, scheduled_hour, scheduled_minute, last_date):
    return (now.hour, now.minute) >= (scheduled_hour, scheduled_minute) and now.date().isoformat() != last_date
