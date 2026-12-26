"""Declarative automation plans: no executable extensions or private data access."""
from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
from .security import Risk

ALLOWED_ACTIONS=frozenset({"System monitoring"})

@dataclass(frozen=True)
class Skill:
    name:str
    action:str
    version:int=1

    def __post_init__(self):
        if type(self.name) is not str or not self.name.strip() or len(self.name)>80 or any(ord(c)<32 or c in "<>" for c in self.name):
            raise ValueError("Invalid skill name")
        if type(self.action) is not str or self.action not in ALLOWED_ACTIONS or type(self.version) is not int or self.version!=1:
            raise ValueError("Unsupported skill action or format")

def parse_skill(raw):
    if not isinstance(raw,(str,bytes)) or len(raw)>8192:
        raise ValueError("Skill manifest exceeds size limit")
    data=json.loads(raw)
    if not isinstance(data,dict) or set(data)!={"name","action","version"}:
        raise ValueError("Invalid manifest fields")
    return Skill(**data)

def read_skill(path):
    with Path(path).open("rb") as f:
        return parse_skill(f.read(8193))

def due(now,hour,minute,last_date):
    if type(hour) is not int or type(minute) is not int or not 0<=hour<24 or not 0<=minute<60:
        return False
    return last_date!=now.date().isoformat() and (now.hour,now.minute)>=(hour,minute)

def run_skill(skill,registry,cancel=None):
    if not isinstance(skill,Skill) or skill.action not in ALLOWED_ACTIONS or dict(registry.agents()).get(skill.action) is not Risk.READ_LOCAL:
        raise PermissionError("Only allowlisted read-only actions are permitted")
    return registry.execute(skill.action,approved=False,cancel=cancel)
