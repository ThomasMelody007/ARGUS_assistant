from dataclasses import dataclass
import csv
import os
import platform
import shutil
import subprocess
import psutil

GIB = 1024 ** 3

@dataclass(frozen=True)
class GPU:
    name: str
    vram_mib: int
    usage_percent: int | None = None
    temperature_c: int | None = None
    source: str = "NVIDIA SMI"
    shared_mib: int | None = None
    free_mib: int | None = None

@dataclass(frozen=True)
class Hardware:
    cpu: str
    logical_cores: int
    ram_bytes: int
    available_ram_bytes: int
    gpus: tuple[GPU, ...]

def _integer(value):
    try:
        return int(value.strip())
    except ValueError:
        return None

def parse_nvidia(output):
    result = []
    for row in csv.reader(output.splitlines()):
        if len(row) not in (4,5):
            continue
        memory = _integer(row[1])
        if memory is None or memory < 0:
            continue
        usage,temperature=_integer(row[2]),_integer(row[3])
        free=_integer(row[4]) if len(row)==5 else None
        if usage is not None and not 0<=usage<=100:usage=None
        if free is not None and not 0<=free<=memory:free=None
        result.append(GPU(row[0].strip(),memory,usage,temperature,free_mib=free))
    return tuple(result)

def merge_adapters(telemetry, adapters):
    """Preserve NVIDIA metrics and supplement adapter inventory without guessing shared VRAM."""
    output=list(telemetry)
    used=set()
    for adapter in adapters:
        name=adapter.name.strip()
        match=next((i for i,gpu in enumerate(telemetry) if i not in used and gpu.name.casefold()==name.casefold()),None)
        shared=adapter.shared_bytes//1024**2
        if match is not None:
            used.add(match)
            gpu=output[match]
            output[match]=GPU(gpu.name,gpu.vram_mib,gpu.usage_percent,gpu.temperature_c,"NVIDIA SMI + DXGI",shared,gpu.free_mib)
        else:
            output.append(GPU(name,adapter.dedicated_bytes//1024**2,source="Windows DXGI",shared_mib=shared))
    return tuple(output)

def detect_hardware():
    gpus = ()
    nvidia = shutil.which("nvidia-smi")
    if nvidia:
        try:
            process = subprocess.run(
                [nvidia, "--query-gpu=name,memory.total,utilization.gpu,temperature.gpu,memory.free", "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=4, check=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            gpus = parse_nvidia(process.stdout)
        except (OSError, subprocess.SubprocessError):
            pass
    if os.name == "nt":
        try:
            from .windows_gpu import enumerate_adapters
            gpus=merge_adapters(gpus,enumerate_adapters())
        except (OSError,ValueError,RuntimeError):
            pass
    memory = psutil.virtual_memory()
    return Hardware(platform.processor() or platform.machine(), os.cpu_count() or 1,
                    memory.total, memory.available, gpus)

def usable_vram_mib(gpu):
    """Current reported free VRAM when available; total otherwise is inventory only."""
    return gpu.vram_mib if gpu.free_mib is None else min(gpu.vram_mib,max(0,gpu.free_mib))


def model_memory_budget(hardware):
    ram_budget=hardware.available_ram_bytes*0.5
    vram_budget=max((usable_vram_mib(gpu)*1024**2*0.6 for gpu in hardware.gpus),default=0)
    return max(ram_budget,vram_budget if hardware.available_ram_bytes>=2*GIB else 0)


def recommend_size(hardware):
    """Conservative approximate quantised-model starting point, not a guarantee."""
    vram = max((usable_vram_mib(gpu) / 1024 for gpu in hardware.gpus), default=0)
    available = hardware.available_ram_bytes / GIB
    if vram >= 12 and available >= 8:
        return "7–8B quantised or smaller; start with a short context."
    if vram >= 5 and available >= 4:
        return "3–4B quantised; monitor available VRAM."
    if available >= 8:
        return "3B quantised CPU model; expect slower responses."
    if available >= 3:
        return "1–2B quantised CPU model."
    return "Insufficient available RAM for a comfortable local model."


def recommend_installed(catalog,hardware):
    """File-size heuristic with memory headroom; not an inference benchmark."""
    budget=model_memory_budget(hardware)
    fits=[m for m in catalog if isinstance(m,dict) and isinstance(m.get("name"),str) and type(m.get("size")) is int
          and 0<m["size"]<=budget and not any(hint in m["name"].casefold() for hint in ("embed","all-minilm","rerank","whisper",":cloud","-cloud"))
          and not m.get("remote_host") and not m.get("remote_model")
          and str(m.get("family","")).casefold() not in ("bert","nomic-bert")]
    return max(fits,key=lambda m:m["size"])["name"] if fits else None
