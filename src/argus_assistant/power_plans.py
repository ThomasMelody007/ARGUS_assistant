"""Read existing Windows power plans; apply only an explicitly selected existing plan."""
from dataclasses import dataclass
import re
import subprocess
import sys
from .computer import system_directory

GUID=r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
PLAN_PATTERN=re.compile(GUID)


@dataclass(frozen=True)
class PowerPlan:
    ident:str
    name:str


def _guid(value):
    if not isinstance(value,str) or not re.fullmatch(GUID,value):
        raise ValueError("Invalid Windows power plan identity.")
    return value.lower()


def _run(*args):
    if sys.platform!="win32":raise RuntimeError("Windows power plans unavailable.")
    path=system_directory()/"powercfg.exe"
    if not path.is_file():raise RuntimeError("Windows powercfg unavailable.")
    result=subprocess.run([str(path),*args],shell=False,capture_output=True,
                          timeout=8,check=True,creationflags=subprocess.CREATE_NO_WINDOW,
                          text=True,errors="replace")
    if len(result.stdout)>65536:raise ValueError("Power plan output exceeds limit.")
    return result.stdout


def parse_active(output):
    found=PLAN_PATTERN.findall(output)
    if len(found)!=1:raise ValueError("Active power plan identity unavailable.")
    return _guid(found[0])


def parse_plans(output):
    plans={}
    for line in output.splitlines():
        found=PLAN_PATTERN.search(line)
        if found is None:continue
        ident=_guid(found.group())
        if ident in plans:raise ValueError("Duplicate power plan identity.")
        label=line[found.end():].strip().removesuffix("*").strip()
        if label.startswith("(") and label.endswith(")"):label=label[1:-1]
        label=" ".join(label.split())[:200] or ident
        plans[ident]=PowerPlan(ident,label)
    if not 1<=len(plans)<=128:raise ValueError("Invalid power plan listing.")
    return tuple(plans.values())


def list_power_plans():
    plans=parse_plans(_run("/list"))
    active=parse_active(_run("/getactivescheme"))
    if active not in {plan.ident for plan in plans}:
        raise RuntimeError("Active power plan does not match current listing.")
    return plans,active


def apply_power_plan(target,expected_current,approved=False):
    if approved is not True:raise PermissionError("Power plan change requires explicit approval.")
    target,expected_current=_guid(target),_guid(expected_current)
    plans,current=list_power_plans()
    if current!=expected_current:raise RuntimeError("Active plan changed; refresh before applying.")
    if target not in {plan.ident for plan in plans}:raise ValueError("Selected power plan is no longer available.")
    if target==current:return current
    _run("/setactive",target)
    after=parse_active(_run("/getactivescheme"))
    if after!=target:raise RuntimeError("Windows did not verify the requested active plan.")
    return after
