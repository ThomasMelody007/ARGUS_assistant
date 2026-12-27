"""Transient GDACS natural hazard points; polygons are not turned into invented points."""
from dataclasses import dataclass
from datetime import datetime,timezone
import math
from .disasters import parse_disasters

KINDS={"TC":"Tropical cyclone","FL":"Flood","WF":"Wildfire","EQ":"Earthquake","VO":"Volcano","DR":"Drought"}
LEVELS={"green":0,"orange":1,"red":2}
COLORS={"green":"#58d8ad","orange":"#ffb765","red":"#ff6d74"}

@dataclass(frozen=True)
class Hazard:
    kind:str
    ident:str
    alert:str
    longitude:float
    latitude:float
    description:str

    @property
    def marker_color(self):return COLORS[self.alert]
    @property
    def marker_size(self):return 4+LEVELS[self.alert]*2

@dataclass(frozen=True)
class HazardMap:
    events:tuple[Hazard,...]
    reported:int
    omitted:int
    retrieved_at:str
    provider_at:str|None
    quality:str


def parse_hazard_map(data,now=None):
    now=now or datetime.now(timezone.utc)
    summary=parse_disasters(data,now)
    selected={}
    for row in data["features"]:
        p=row["properties"]
        kind=p["eventtype"].upper()
        if kind not in KINDS:continue
        ident=str(p["eventid"])
        alert=p["alertlevel"].casefold()
        geometry=row.get("geometry")
        candidate=None
        if isinstance(geometry,dict) and geometry.get("type")=="Point":
            coords=geometry.get("coordinates")
            if isinstance(coords,list) and len(coords)>=2 and all(type(x) in (int,float) and math.isfinite(x) for x in coords[:2]) and -180<=coords[0]<=180 and -90<=coords[1]<=90:
                name=p.get("eventname") or p.get("name")
                description=" ".join(name.split())[:240] if isinstance(name,str) else ""
                candidate=Hazard(kind,ident,alert,coords[0],coords[1],description or KINDS[kind])
        key=(kind,ident)
        previous=selected.get(key)
        if previous is None or LEVELS[alert]>previous[0] or (LEVELS[alert]==previous[0] and previous[1] is None):
            selected[key]=(LEVELS[alert],candidate)
    events=tuple(sorted((event for _,event in selected.values() if event is not None),key=lambda e:LEVELS[e.alert],reverse=True))
    return HazardMap(events,len(selected),len(selected)-len(events),summary[0].retrieved_at,
                     summary[0].provider_at,summary[0].quality)
