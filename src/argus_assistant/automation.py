"""Declarative automation plans: no executable extensions or private data access."""
from dataclasses import dataclass
from datetime import datetime
import json
from .file_management import _regular_path
from .agents import AgentResult
from .security import Risk

ALLOWED_ACTIONS=frozenset({"System monitoring","Cached global intelligence","Defensive cyber catalog"})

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

@dataclass(frozen=True)
class Workflow:
    name:str
    actions:tuple
    version:int=2

    def __post_init__(self):
        if type(self.actions) is not tuple or not 1<=len(self.actions)<=3 or type(self.version) is not int or self.version!=2:
            raise ValueError("Select one to three local actions")
        for action in self.actions:
            Skill(self.name,action)
        if len(set(self.actions))!=len(self.actions):
            raise ValueError("Duplicate workflow actions")

def steps(skill):
    if isinstance(skill,Skill):return (skill.action,)
    if isinstance(skill,Workflow):return skill.actions
    raise ValueError("Invalid skill")

def encode_skill(skill):
    fields={"name":skill.name,"version":skill.version}
    if isinstance(skill,Skill):fields["action"]=skill.action
    elif isinstance(skill,Workflow):fields["actions"]=list(skill.actions)
    else:raise ValueError("Invalid skill")
    return json.dumps(fields,ensure_ascii=False)

def _unique_fields(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError("Duplicate manifest field")
        result[key]=value
    return result


def parse_skill(raw):
    if not isinstance(raw,(str,bytes)) or len(raw)>8192:
        raise ValueError("Skill manifest exceeds size limit")
    data=json.loads(raw,object_pairs_hook=_unique_fields)
    if not isinstance(data,dict):raise ValueError("Invalid manifest fields")
    if set(data)=={"name","action","version"}:return Skill(**data)
    if set(data)=={"name","actions","version"} and isinstance(data["actions"],list):
        return Workflow(data["name"],tuple(data["actions"]),data["version"])
    raise ValueError("Invalid manifest fields")

def read_skill(path):
    with _regular_path(path).open("rb") as f:
        return parse_skill(f.read(8193))

def due(now,hour,minute,last_date):
    if type(hour) is not int or type(minute) is not int or not 0<=hour<24 or not 0<=minute<60:
        return False
    return last_date!=now.date().isoformat() and (now.hour,now.minute)>=(hour,minute)

def run_skill(skill,registry,cancel=None):
    actions=steps(skill)
    risks=dict(registry.agents())
    if any(a not in ALLOWED_ACTIONS or risks.get(a) is not Risk.READ_LOCAL for a in actions):
        raise PermissionError("Only allowlisted read-only actions are permitted")
    if isinstance(skill,Skill):
        return registry.execute(skill.action,approved=False,cancel=cancel)
    results=registry.execute_batch(actions,cancel=cancel)
    status="cancelled" if cancel is not None and cancel.is_set() else "completed" if len(results)==len(actions) and all(r.status=="completed" for r in results) else "partial"
    return AgentResult(skill.name,status,"\n\n".join(f"{r.agent} · {r.status}\n{r.output}" for r in results),datetime.now().astimezone().isoformat())
