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
