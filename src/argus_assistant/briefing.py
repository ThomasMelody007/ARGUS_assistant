from datetime import datetime, timezone, timedelta
from .recurring import subscription_candidates
from .system_monitor import Sampler
from .planner import event_on_date,event_time_label

BRIEFING_SECTIONS = frozenset(("planner", "timetable", "system", "weather", "unavailable", "intelligence", "economics", "benchmark", "partners", "graph", "news", "travel", "world_news"))

EXTERNAL_SECTIONS = ("Weather", "Email", "News", "Travel", "Banking", "Investments", "Fitness", "Global intelligence")

def build_briefing(planner=None, sampler=None, now=None, weather=None, ledger=None, portfolio=None, timetable=None, sections=None, compact=False, intelligence=None, economics=None, benchmark=None, partners=None, graph=None, news=None, travel=None, world_news=None):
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
            events = [row for row in planner.list("event") if event_on_date(row,now)]
            due = planner.due(now)
            upcoming = planner.upcoming(now)
            lines += ["", "Today's calendar"]
            lines += capped([f"• {event_time_label(row,now)} — {row['title']}" for row in events]) or ["No local events today."]
            lines += ["", "Due tasks and assignments"]
            lines += capped([f"• {row.get('module', '') + ' — ' if row.get('module') else ''}{row['title']}" for row in due]) or ["No overdue local tasks or assignments."]
            lines += ["", "Upcoming deadlines · next seven days"]
            lines += capped([f"• {datetime.fromisoformat(row['when']).astimezone(now.tzinfo).strftime('%d %b %H:%M')} — {row.get('module', '') + ' — ' if row.get('module') else ''}{row['title']}" for row in upcoming]) or ["No upcoming dated tasks or assignments."]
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
        if weather.fresh(now):lines += ["",weather.summary()]
        else:
            lines += ["","Weather: stored forecast expired or has invalid timestamps. Approve a new lookup."]
            weather=None
    if ledger is not None:
        try:
            amounts=ledger.month(now.strftime("%Y-%m"))
            lines += ["", "Finance · manual records only"]
            lines += [f"{currency}: income {values['income']:,.2f}, gross spending {values['spending']:,.2f}" for currency,values in amounts.items()] or ["No recorded transactions this month."]
        except Exception:
            lines += ["", "Finance: encrypted records unavailable"]
        try:
            balances=ledger.balances()
            lines += ["", "Recorded account balances (not live)"]
            lines += capped([f"• {r['name']}: {r['currency']} {r['balance']:,.2f}" for r in balances]) or ["No accounts recorded."]
            start=now.date().isoformat()
            end=(now.date()+timedelta(days=7)).isoformat()
            outflows=[r for r in subscription_candidates(ledger.transactions(),ledger.accounts(),now.date()) if start<=r["next_estimate"]<=end]
            lines += ["", "Estimated recurring outflows in the next seven days (not confirmed bills)"]
            lines += capped([f"• {r['next_estimate']} — {r['description']} · {r['currency']} {r['amount']:,.2f}" for r in outflows]) or ["No matching estimates from recorded data."]
        except Exception:
            lines += ["", "Recorded balances or recurring estimates unavailable."]
        try:
            from .bills import BillBook,due_summary
            upcoming=BillBook(ledger).upcoming(now.date())
            lines += ["", "Confirmed local commitments · overdue and next seven days (not bank verified)"]
            lines += capped([due_summary(row,now.date()) for row in upcoming]) or ["No confirmed local commitments due."]
        except Exception:
            lines.append("Confirmed local commitment register unavailable.")
    if portfolio is not None:
        try:
            totals=portfolio.totals()
            lines += ["", "Investments · recorded prices, not continuously live"]
            lines += [f"{currency}: known value {values['known_value']:,.2f}, P&L {values['known_pnl']:,.2f}, unpriced {values['unpriced']}" for currency,values in totals.items()] or ["No recorded holdings."]
        except Exception:
            lines += ["", "Investments: encrypted records unavailable"]
    if "intelligence" in sections and intelligence is not None:
        lines += ["", "Global intelligence · last stored aggregate observations (not live)"]
        try:
            rows=intelligence.latest(100)
            entries=[]
            for row in rows:
                received=datetime.fromisoformat(row.retrieved_at)
                age=now.astimezone(timezone.utc)-received.astimezone(timezone.utc)
                freshness="Stored snapshot >15 min old or clock mismatch" if age.total_seconds()>900 or age.total_seconds()<0 else "Recently collected snapshot"
                entries.append(f"• {row.metric}: {row.count} · {row.quality} · {freshness} · collected {row.retrieved_at} · {row.source}")
            lines += capped(entries) or ["No stored aggregate observations. Collect data in Global Intelligence first."]
        except Exception:
            lines += ["Stored intelligence history unavailable."]
    if "economics" in sections and economics is not None:
        from .economic_data import SERIES,ATTRIBUTION
        lines += ["", "UK economic intelligence · stored official releases (not live or forecasts)"]
        for key in SERIES:
            try:
                rows=economics.latest_release(key)
                if rows:
                    row=rows[0]
                    lines.append(f"• {row.label}: {row.value}% ({row.period}) · published {row.release_at} · collected {row.retrieved_at} · {row.source}")
                else:
                    lines.append(f"• {key}: no stored ONS release.")
            except Exception:
                lines.append(f"• {key}: stored release unavailable.")
        lines.append(ATTRIBUTION+" Historical values may be revised.")
    if "benchmark" in sections and benchmark is not None:
        lines += ["", "Historical research benchmark · explicitly retained summary (not live or a forecast)"]
        try:
            rows=benchmark.list()
            if not rows:
                lines.append("No saved benchmark summaries. Evaluate and save a historical dataset first.")
            else:
                row=rows[0]
                lines.append(f"• Saved {row['saved_at']} · input window {row['input_start']} to {row['input_end']} · dataset SHA-256 {row['dataset_sha256']}")
                lines.append(f"• Holdout MAE {row['mae']*100:.3f} percentage points · zero-return baseline {row['zero_return_mae']*100:.3f} · observed coverage {row['observed_coverage']:.1%} · {row['test_count']} held-out outcomes")
                from .forecast_history import compare_prior
            lines.append(compare_prior(row,rows))
            lines.append("Source availability is user-supplied. Historical accuracy does not establish future performance.")
        except Exception:
            lines.append("Encrypted benchmark history unavailable.")
    if "partners" in sections and partners is not None:
        from .integrations import describe
        lines += ["", "ARGUS partner intelligence · approved aggregate imports"]
        try:
            lines += capped([describe(snapshot,now) for snapshot in partners.list()]) or ["No saved partner snapshots."]
        except Exception:
            lines.append("Encrypted partner dashboard unavailable.")
    if "graph" in sections:
        lines += ["", "Outlook · approved previously fetched session metadata"]
        for preview in graph or ():
            lines.append(preview.summary(now))
        if not graph:lines.append("No session previews available. Fetch an approved Outlook preview first.")
    if "world_news" in sections:
        lines += ["", "International news · cached public topic preview"]
        if world_news is None:lines.append("No previously fetched topic. Collect a preview in Global Intelligence first.")
        else:lines.append(world_news.summary(now,compact))
    if "news" in sections:
        lines += ["", "Official news · cached public topic preview"]
        if news is None:lines.append("No previously fetched topic. Collect a preview in Official news first.")
        else:lines.append(news.summary(now,compact))
    if "travel" in sections:
        lines += ["", "Travel · London TfL cached statuses, not local route estimates"]
        for snapshot in travel or ():lines.append(snapshot.summary(now,compact))
        if not travel:lines.append("No previously collected London transport status.")
    if "unavailable" in sections:
        lines += ["", "Not connected or implemented in this build:"]
        lines += [f"• {section}" for section in EXTERNAL_SECTIONS if (section != "Weather" or ("weather" in sections and weather is None)) and (section != "Banking" or ledger is None) and (section != "Investments" or portfolio is None) and (section != "Travel" or "travel" not in sections or not travel) and (section != "News" or not (("news" in sections and news is not None) or ("world_news" in sections and world_news is not None))) and (section != "Global intelligence" or intelligence is None or "intelligence" not in sections)]
    return "\n".join(lines)

def should_run(now, scheduled_hour, scheduled_minute, last_date):
    return (now.hour, now.minute) >= (scheduled_hour, scheduled_minute) and now.date().isoformat() != last_date
