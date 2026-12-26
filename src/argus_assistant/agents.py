"""Trusted, fixed-function specialist agents. AI text cannot register actions."""
from dataclasses import dataclass
from datetime import datetime,timezone
import logging
import re
from threading import Event
from .security import Action,ActionGate,Risk,Credentials
from .system_monitor import Sampler
from .planner import Planner
from .briefing import build_briefing
from .finance import Ledger
from .investments import Portfolio
from .habits import Habits
from .osiris import ObservationStore

@dataclass(frozen=True)
class AgentResult:
    agent: str
    status: str
    output: str
    timestamp: str

class AgentRegistry:
    def __init__(self,actions):
        self._actions=dict(actions)
        self._gate=ActionGate(self._actions)

    def agents(self):
        return [(name,action.risk) for name,action in self._actions.items()]

    def execute(self,name,approved=False,cancel=None):
        cancel=cancel or Event()
        now=datetime.now(timezone.utc).isoformat()
        logger=logging.getLogger("argus")
        if cancel.is_set():
            return AgentResult(name,"cancelled","",now)
        try:
            output=self._gate.run(name,approved=approved)
            if cancel.is_set():
                return AgentResult(name,"cancelled","",now)
            logger.info("Agent completed: %s",name if name in self._actions else "unknown")
            return AgentResult(name,"completed",str(output),now)
        except PermissionError:
            logger.info("Agent action denied")
            return AgentResult(name,"denied","Explicit approval required or agent unavailable.",now)
        except Exception:
            logger.info("Agent action failed")
            return AgentResult(name,"failed","Data could not be securely retrieved.",now)

def default_registry(runtime):
    root=runtime.config.root
    def system():
        s=Sampler().sample()
        return f"CPU {s.cpu_percent:.0f}% · RAM {s.memory_percent:.0f}% · storage {s.disk_percent:.0f}%"
    def briefing():
        return build_briefing(Planner(root/"planner.db",Credentials()))
    def finance():
        rows=Ledger(root/"finance.db",Credentials()).balances()
        return "\n".join(f"{r['name']}: {r['currency']} {r['balance']:,.2f}" for r in rows) or "No manually recorded accounts."
    def investments():
        totals=Portfolio(root/"investments.db",Credentials()).totals()
        return "\n".join(f"{c}: priced value {v['known_value']:,.2f}; P&L {v['known_pnl']:,.2f}; unpriced {v['unpriced']}" for c,v in totals.items()) or "No manually recorded holdings."
    def productivity():
        planner=Planner(root/"planner.db",Credentials())
        tasks=planner.list("task") + planner.list("assignment")
        return f"{sum(not t['done'] for t in tasks)} open tasks/assignments · {len(planner.due())} due · {len(planner.list('event'))} calendar entries"
    def habits():
        rows=Habits(root/"habits.db",Credentials()).list()
        return "\n".join(f"{r['name']}: {'done today' if r['today'] else 'open today'} · streak {r['streak']} days" for r in rows) or "No tracked habits."
    def intelligence():
        store=ObservationStore(root/"osiris.db")
        rows=[]
        for metric in ("Reported aircraft","Reported satellites","Weather events","Reported incidents","Commercial aircraft","Reported vessels","Reported ports"):
            found=store.history(metric,1)
            if found:
                row=found[0]
                rows.append(f"{metric}: {row.count} · retrieved {row.retrieved_at} · {row.quality}")
        return "\n".join(rows) or "No previously collected OSIRIS observations. No live request was made."
    return AgentRegistry({
        "System monitoring":Action(Risk.READ_LOCAL,system),
        "Morning briefing":Action(Risk.SENSITIVE,briefing),
        "Finance summary":Action(Risk.SENSITIVE,finance),
        "Investment summary":Action(Risk.SENSITIVE,investments),
        "Productivity summary":Action(Risk.SENSITIVE,productivity),
        "Habits summary":Action(Risk.SENSITIVE,habits),
        "Cached global intelligence":Action(Risk.READ_LOCAL,intelligence),
    })


ROUTES={
    "System monitoring":{"cpu","ram","memory usage","hardware","storage","computer"},
    "Morning briefing":{"briefing","morning summary"},
    "Finance summary":{"bank balance","spending","finance","transactions","budget"},
    "Investment summary":{"investment","investments","portfolio","holdings"},
    "Productivity summary":{"tasks","calendar","deadlines","assignments","timetable"},
    "Habits summary":{"habits","streak","habit"},
    "Cached global intelligence":{"osiris","global intelligence","maritime","flight counts"},
}

def suggest_agent(text):
    """Explainable keyword suggestion; does not run or approve an action."""
    if not isinstance(text,str) or len(text)>1000:
        return None
    matches=[name for name,terms in ROUTES.items() if any(re.search(r"(?<!\w)"+re.escape(term)+r"(?!\w)",text.casefold()) for term in terms)]
    return matches[0] if len(matches)==1 else None
