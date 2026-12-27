"""Aggregate Global Disaster Awareness and Coordination System returned events."""
from datetime import datetime,timezone
import http.client
import json
from .osiris import Observation,IntelligenceUnavailable

HOST="www.gdacs.org"
PATH="/gdacsapi/api/Events/geteventlist/EVENTS4APP"
SOURCE="https://"+HOST+PATH
ATTRIBUTION="Global Disaster Awareness and Coordination System (GDACS)"


def parse_disasters(data,now=None):
    now=now or datetime.now(timezone.utc)
    if not isinstance(data,dict) or data.get("type")!="FeatureCollection" or not isinstance(data.get("features"),list):
        raise ValueError("Invalid GDACS GeoJSON collection")
    features=data["features"]
    if len(features)>100:
        raise ValueError("Unexpected GDACS event list size")
    events={}
    levels={"green":0,"orange":1,"red":2}
    for row in features:
        if not isinstance(row,dict) or not isinstance(row.get("properties"),dict):
            raise ValueError("Invalid GDACS event")
        p=row["properties"]
        kind=p.get("eventtype")
        ident=p.get("eventid")
        alert=p.get("alertlevel")
        if not isinstance(kind,str) or not kind.strip() or type(ident) not in (int,str) or not str(ident).isdigit() or not isinstance(alert,str) or alert.casefold() not in levels:
            raise ValueError("Invalid disaster type or severity")
        key=(kind.upper(),str(ident))
        events[key]=max(events.get(key,0),levels[alert.casefold()])
    labels={"TC":"Tropical cyclone","FL":"Flood","WF":"Wildfire","EQ":"Earthquake","VO":"Volcano","DR":"Drought"}
    published=None
    stamp=data.get("datetime")
    if isinstance(stamp,str):
        try:
            candidate=datetime.fromisoformat(stamp.replace("Z","+00:00"))
            if candidate.tzinfo is not None:
                published=candidate.astimezone(timezone.utc)
        except ValueError:
            pass
    quality=f"{ATTRIBUTION} · returned recent events (max 100), not all hazards"
    if published is None:
        quality+=" · provider timestamp unavailable"
    elif abs((now-published).total_seconds())>3600:
        quality+=" · old release or clock mismatch"
    counts={f"GDACS {label} events returned":sum(kind==code for kind,_ in events) for code,label in labels.items()}
    counts["GDACS orange/red events returned"]=sum(level>=1 for level in events.values())
    return [Observation(metric,count,now.isoformat(),published.isoformat() if published else None,SOURCE,quality)
            for metric,count in counts.items()]


class DisasterClient:
    def fetch(self,*,approved=False):
        return self._fetch(parse_disasters,approved=approved)

    def fetch_map(self,*,approved=False):
        from .disaster_map import parse_hazard_map
        return self._fetch(parse_hazard_map,approved=approved)

    def _fetch(self,parser,*,approved=False):
        if approved is not True:
            raise PermissionError("GDACS public lookup requires approval")
        connection=http.client.HTTPSConnection(HOST,timeout=15)
        try:
            connection.request("GET",PATH,headers={"Accept":"application/geo+json, application/json","User-Agent":"ARGUS-Assistant"})
            response=connection.getresponse()
            if response.status!=200:
                raise IntelligenceUnavailable("GDACS feed unavailable")
            limit=8*1024*1024
            raw=response.read(limit+1)
            if len(raw)>limit:
                raise IntelligenceUnavailable("GDACS response too large")
            return parser(json.loads(raw))
        except (ValueError,TypeError,OSError,http.client.HTTPException) as exc:
            raise IntelligenceUnavailable("GDACS feed unreachable or invalid") from exc
        finally:
            connection.close()
