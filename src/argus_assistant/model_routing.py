"""Explainable local-only task routing. Never downloads or invokes a provider."""
from dataclasses import dataclass
import re
from .hardware import GIB

@dataclass(frozen=True)
class Route:
    name: str
    task: str
    reason: str

def model_task(prompt):
    if re.search(r"\b(code|coding|debug|python|javascript|typescript|refactor|programming|sql|stack trace)\b",prompt,re.I):
        return "coding"
    if re.search(r"\b(brief|concise|quick|one sentence|short answer)\b",prompt,re.I):
        return "concise"
    return "general"

def route_model(catalog,hardware,prompt):
    """Prefer a suitable installed model using size headroom and model-name hints.

    Name hints are not capability guarantees. Unknown models remain manual choices.
    """
    task=model_task(prompt)
    ram=hardware.available_ram_bytes*0.5
    vram=max((gpu.vram_mib*1024**2*0.6 for gpu in hardware.gpus),default=0)
    budget=max(ram,vram if hardware.available_ram_bytes>=2*GIB else 0)
    candidates=[]
    for row in catalog:
        if not isinstance(row,dict):
            continue
        name,size=row.get("name"),row.get("size")
        if not isinstance(name,str) or not name or type(size) is not int or not 0<size<=budget:
            continue
        low=name.casefold()
        if any(hint in low for hint in ("embed","all-minilm","rerank","whisper",":cloud","-cloud")) or str(row.get("family","")).casefold() in ("bert","nomic-bert") or row.get("remote_host") or row.get("remote_model"):
            continue
        coding=any(hint in low for hint in ("coder","codegemma","codellama","starcoder","codestral","deepseek-coder"))
        chat=any(hint in low for hint in ("instruct","chat","llama","qwen","gemma","mistral","smollm","phi","deepseek","granite"))
        if not (coding or chat):
            continue
        preference=int(coding if task=="coding" else not coding)
        candidates.append((preference,-size if task=="concise" else size,name))
    if not candidates:
        return None
    preference,_,name=max(candidates)
    reason=("task/name match" if preference else "compatible fallback")+"; conservative file-size headroom"
    return Route(name,task,reason)
