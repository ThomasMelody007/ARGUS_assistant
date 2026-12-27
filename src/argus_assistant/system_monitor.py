from dataclasses import dataclass
from pathlib import Path
import psutil
import time

@dataclass(frozen=True)
class SystemSample:
    cpu_percent: float
    memory_percent: float
    memory_used: int
    memory_total: int
    disk_percent: float
    disk_free: int
    sent_per_second: float | None
    received_per_second: float | None

class Sampler:
    def __init__(self, path=None):
        self.path = path or Path.home()
        self.previous = None
        psutil.cpu_percent(interval=None)

    def sample(self):
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage(str(self.path))
        now = time.monotonic()
        net = psutil.net_io_counters()
        sent = received = None
        if self.previous and net is not None:
            last_time, last_net = self.previous
            elapsed = now - last_time
            if elapsed > 0 and net.bytes_sent >= last_net.bytes_sent and net.bytes_recv >= last_net.bytes_recv:
                sent = (net.bytes_sent - last_net.bytes_sent) / elapsed
                received = (net.bytes_recv - last_net.bytes_recv) / elapsed
        self.previous = (now, net) if net is not None else None
        return SystemSample(psutil.cpu_percent(interval=None), memory.percent, memory.used, memory.total,
                            disk.percent, disk.free, sent, received)

def health_report(sample,hardware,now=None):
    from datetime import datetime,timezone
    now=now or datetime.now(timezone.utc)
    gib=1024**3
    lines=["ARGUS system snapshot",f"Captured: {now.isoformat()}",
           f"CPU: {hardware.cpu} · {hardware.logical_cores} logical cores · {sample.cpu_percent:.1f}% usage",
           f"RAM: {sample.memory_used/gib:.2f}/{sample.memory_total/gib:.2f} GiB ({sample.memory_percent:.1f}%)",
           f"Storage: {sample.disk_free/gib:.2f} GiB free · {sample.disk_percent:.1f}% used",
           "GPU readings:"]
    for gpu in hardware.gpus:
        lines.append(f"{gpu.name} · {gpu.vram_mib} MiB dedicated VRAM · free {str(gpu.free_mib)+' MiB' if gpu.free_mib is not None else 'unavailable'} · {gpu.source} · utilization {gpu.usage_percent if gpu.usage_percent is not None else 'unavailable'} · temperature {gpu.temperature_c if gpu.temperature_c is not None else 'unavailable'} °C")
    if not hardware.gpus:
        lines.append("GPU readings unavailable.")
    lines.append("Shared system memory is not dedicated VRAM. Free VRAM is a point-in-time reading; when unavailable, total memory is inventory only. GPU compute compatibility is not verified.")
    lines.append("This is a point-in-time diagnostic snapshot, not a hardware health guarantee.")
    return "\n".join(lines)
