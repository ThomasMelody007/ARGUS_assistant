"""Trusted, fixed-function specialist agents. AI text cannot register actions."""
from dataclasses import dataclass
from datetime import datetime,timezone
import logging
from threading import Event
from .security import Action,ActionGate,Risk,Credentials
from .system_monitor import Sampler
from .planner import Planner
from .briefing import build_briefing
from .finance import Ledger
from .investments import Portfolio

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
    return AgentRegistry({
        "System monitoring":Action(Risk.READ_LOCAL,system),
        "Morning briefing":Action(Risk.SENSITIVE,briefing),
        "Finance summary":Action(Risk.SENSITIVE,finance),
        "Investment summary":Action(Risk.SENSITIVE,investments),
    })
