"""Local development environment snapshot; never executes binaries or installs."""
import json,re,tomllib
from .file_management import _regular_path

LIMIT=128*1024

def _read(root,relative):
    try:
        path=_regular_path(root/relative)
        with path.open("rb") as stream:payload=stream.read(LIMIT+1)
        if len(payload)>LIMIT:return "oversize",None
        return "present",payload.decode("utf-8-sig")
    except FileNotFoundError:return "absent",None
    except (OSError,ValueError,UnicodeError):return "unavailable",None

def _constraint(value):
    if isinstance(value,str) and 0<len(value)<=100 and re.fullmatch(r"[A-Za-z0-9 .<>=!~^*|,+_-]+",value):
        return value
    return None

def environment_report(root):
    root=_regular_path(root,True)
    lines=["Development environment snapshot (read-only; no binaries executed)."]
    status,text=_read(root,"pyproject.toml")
    lines.append(f"pyproject.toml: {status}")
    if text is not None:
        try:
            data=tomllib.loads(text)
            project=data.get("project",{})
            if not isinstance(project,dict):raise ValueError()
            constraint=_constraint(project.get("requires-python"))
            if constraint:lines.append("  Declared Python constraint: "+constraint)
            deps=project.get("dependencies")
            if isinstance(deps,list):lines.append(f"  Declared dependency entries: {len(deps)}")
        except (ValueError,TypeError,RecursionError):lines.append("  Manifest could not be parsed.")
    status,text=_read(root,"requirements.txt")
    lines.append(f"requirements.txt: {status}")
    if text is not None:
        lines.append(f"  Non-blank, non-comment lines: {sum(bool(s.strip()) and not s.lstrip().startswith('#') for s in text.splitlines())} (not resolved packages)")
    status,text=_read(root,"package.json")
    lines.append(f"package.json: {status}")
    if text is not None:
        try:
            data=json.loads(text)
            if not isinstance(data,dict):raise ValueError()
            engines=data.get("engines",{})
            if isinstance(engines,dict):
                node=_constraint(engines.get("node"))
                if node:lines.append("  Declared Node constraint: "+node)
            for label in ("dependencies","devDependencies"):
                dependencies=data.get(label)
                if isinstance(dependencies,dict):lines.append(f"  Declared {label}: {len(dependencies)}")
        except (ValueError,RecursionError):lines.append("  Manifest could not be parsed.")
    for env in (".venv","venv"):
        status,text=_read(root,f"{env}/pyvenv.cfg")
        lines.append(f"{env}/pyvenv.cfg: {status}")
        if text is not None:
            for row in text.splitlines():
                key,sep,value=row.partition("=")
                if sep and key.strip().casefold()=="version" and re.fullmatch(r"\d+\.\d+(?:\.\d+)?",value.strip()):
                    lines.append("  Recorded Python version: "+value.strip())
                    break
            candidates=(f"{env}/Scripts/python.exe",f"{env}/bin/python")
            present=False
            for candidate in candidates:
                try:_regular_path(root/candidate);present=True
                except (OSError,ValueError):pass
            lines.append("  Regular interpreter file detected: "+("yes" if present else "not verified (links are excluded)"))
    lines.append("Declared constraints and config files are not proof of installed packages, interpreter health or compatibility. No environment was modified.")
    return "\n".join(lines)
