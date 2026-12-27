"""Transient, attributed natural-hazard observations; never persisted."""
from dataclasses import dataclass
from datetime import datetime, timezone
import math
from .earthquakes import parse_feed


@dataclass(frozen=True)
class Quake:
    ident: str
    longitude: float
    latitude: float
    depth: float
    magnitude: float
    place: str
    occurred_at: str


@dataclass(frozen=True)
class MapSnapshot:
    events: tuple[Quake, ...]
    omitted: int
    reported: int
    provider_at: str
    retrieved_at: str
    quality: str


def parse_map(data, now=None):
    now = now or datetime.now(timezone.utc)
    summary = parse_feed(data, now)[0]
    events = []
    for row in data["features"]:
        props = row["properties"]
        if props.get("type") != "earthquake" or props["mag"] < 2.5:
            continue
        geometry = row.get("geometry")
        if not isinstance(geometry, dict) or geometry.get("type") != "Point":
            continue
        coords = geometry.get("coordinates")
        if not isinstance(coords, list) or len(coords) != 3 or any(
            type(x) not in (int, float) or not math.isfinite(x) for x in coords
        ):
            continue
        lon, lat, depth = coords
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            continue
        timestamp = props.get("time")
        if type(timestamp) is not int:
            continue
        try:
            occurred = datetime.fromtimestamp(timestamp / 1000, timezone.utc)
        except (OverflowError, OSError, ValueError):
            continue
        place = props.get("place")
        place = " ".join(place.split())[:240] if isinstance(place, str) else ""
        events.append(Quake(row["id"], lon, lat, depth, props["mag"],
                            place or "Location description unavailable", occurred.isoformat()))
    return MapSnapshot(tuple(sorted(events, key=lambda q: q.magnitude, reverse=True)),
                       summary.count - len(events), summary.count, summary.provider_at,
                       summary.retrieved_at, summary.quality)
