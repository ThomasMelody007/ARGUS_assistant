"""Recorded productivity snapshot, no inferred activity or external services."""
from datetime import datetime, timedelta


def week_key(now):
    year, week, _ = now.isocalendar()
    return f"{year}-W{week:02d}"


def should_review(now, previous):
    """Sunday after 18:00 local time; at most once per ISO week."""
    return now.weekday() == 6 and now.hour >= 18 and week_key(now) != previous


def build_review(planner, habits, goals, now=None):
    now = now or datetime.now().astimezone()
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Review requires timezone-aware current time")
    first = now.date() - timedelta(days=6)
    text = [f"Weekly review · {first:%d %b %Y} – {now:%d %b %Y}", "Recorded local data only; not an activity or performance assessment."]
    try:
        tasks = [r for r in planner.list() if r["kind"] in ("task", "assignment")]
        completed = [r for r in tasks if r["done"] and r.get("completed_at") and first <= datetime.fromisoformat(r["completed_at"]).astimezone(now.tzinfo).date() <= now.date() and datetime.fromisoformat(r["completed_at"]) <= now]
        unknown = sum(r["done"] and not r.get("completed_at") for r in tasks)
        due = [r for r in tasks if not r["done"] and r["when"] and datetime.fromisoformat(r["when"]) <= now]
        text.extend(["", "Tasks and university assignments", f"Completed with a recorded date in this period: {len(completed)}", f"Open: {sum(not r['done'] for r in tasks)} · Due: {len(due)}", f"Older completed records without a timestamp: {unknown} (excluded from weekly count)"])
    except Exception:
        text.extend(["", "Planner: unavailable"])
    try:
        rows = habits.list(now.date())
        text.extend(["", "Habits · completion days in this period"])
        text.extend([f"• {r['name']}: {r['last7']}/7 days" for r in rows] or ["No habits recorded."])
    except Exception:
        text.extend(["", "Habits: unavailable"])
    try:
        rows = goals.list(now.date())
        text.extend(["", "Personal goals · current manually entered progress"])
        text.extend([f"• {r['title']}: {r['progress']}% · {r['status']}" for r in rows] or ["No goals recorded."])
    except Exception:
        text.extend(["", "Goals: unavailable"])
    return "\n".join(text)
