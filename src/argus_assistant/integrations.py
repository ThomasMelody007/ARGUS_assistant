"""Read-only import of documented ARGUS System export or versioned aggregate snapshots."""
from dataclasses import dataclass
from datetime import datetime,timezone
import json
import math
from pathlib import Path

PRODUCTS={"ARGUS System","ARGUS Sentinel","ARGUS Vision","ARGUS Performance","ARGUS Identity"}
ALLOWED_METRICS={
    "ARGUS System":{"cpu_percent","ram_percent","gpu_temperature_c","fps"},
    "ARGUS Sentinel":{"observed_devices","alerts"},
    "ARGUS Vision":{"connected_cameras","active_cameras"},
    "ARGUS Performance":{"weekly_running_km","weekly_rowing_km","sessions"},
    "ARGUS Identity":{"inventory_entries"},
}
@dataclass(frozen=True)
class Snapshot:
    application: str
    timestamp: str | None
    metrics: dict
    mode: str

def _metric(value):
    return value if type(value) in (float,int) and math.isfinite(value) else None

def load_snapshot(path, application):
    path=Path(path)
    if application not in PRODUCTS or path.stat().st_size>5*1024*1024:
        raise ValueError("Unsupported application or oversized export")
    data=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data,dict):
        raise ValueError("Invalid export")
    if application=="ARGUS System" and isinstance(data.get("system"),dict):
        system=data["system"]
        metrics={"cpu_percent":_metric(system.get("cpu")),"ram_percent":_metric(system.get("ram"))}
        timestamp=None
        if _metric(system.get("time")) is not None:
            try:
                timestamp=datetime.fromtimestamp(system["time"],timezone.utc).isoformat()
            except (OverflowError,OSError,ValueError):
                pass
        return Snapshot(application,timestamp,{k:v for k,v in metrics.items() if v is not None},"Imported telemetry export")
    if data.get("schema")!="argus.snapshot.v1" or data.get("application")!=application or not isinstance(data.get("metrics"),dict):
        raise ValueError("Export format unsupported for this application")
    timestamp=datetime.fromisoformat(data["timestamp"].replace("Z","+00:00"))
    if timestamp.tzinfo is None:
        raise ValueError("Snapshot must include timezone")
    metrics={key:_metric(value) for key,value in data["metrics"].items() if key in ALLOWED_METRICS[application]}
    return Snapshot(application,timestamp.astimezone(timezone.utc).isoformat(),{k:v for k,v in metrics.items() if v is not None},"Imported protocol snapshot; source unverified")
