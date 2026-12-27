"""Bounded London transport status snapshots and official UK travel source links."""
from dataclasses import dataclass
from datetime import datetime,timezone
import http.client,json,re
from urllib.parse import urlencode

HOST="api.tfl.gov.uk"
PATHS={"London Underground":"/line/mode/tube/status","London road corridors":"/road"}
SOURCE_LINKS={
    "TfL live status":"https://tfl.gov.uk/tube-dlr-overground/status/",
    "National Highways travel updates":"https://nationalhighways.co.uk/roads-and-travel/live-travel-updates/",
    "National Highways planned closures":"https://nationalhighways.co.uk/roads-and-travel/live-travel-updates/road-closure-report/",
}
ATTRIBUTION="Powered by TfL Open Data · https://tfl.gov.uk/corporate/terms-and-conditions/transport-data-service"
LIMIT=1024*1024

@dataclass(frozen=True)
class TravelPreview:
    kind:str
    retrieved_at:str
    rows:tuple

    def summary(self,now=None,compact=False):
        now=now or datetime.now(timezone.utc)
        age=(now-datetime.fromisoformat(self.retrieved_at)).total_seconds()
        if not 0<=age<=300:return f"{self.kind}: cached TfL status expired; approve a fresh lookup."
        maximum=5 if compact else 20
        return "\n".join([f"{self.kind} · {len(self.rows)} provider rows · retrieved {self.retrieved_at}",
            *(self.rows[:maximum]),*(["More rows available in Travel."] if len(self.rows)>maximum else []),
            ATTRIBUTION,"Status is not a journey estimate or a guarantee; check official updates before travel."])

def _label(value,limit=250):
    if not isinstance(value,str) or not value.strip() or len(value)>limit:raise ValueError("Invalid transport label")
    return " ".join(value.split())

def parse_status(data,kind,now=None):
    if kind not in PATHS or not isinstance(data,list) or not 1<=len(data)<=200:
        raise ValueError("Invalid transport feed")
    rows=[]
    for item in data:
        if not isinstance(item,dict):raise ValueError("Invalid transport entry")
        if kind=="London Underground":
            name=_label(item.get("name"))
            statuses=item.get("lineStatuses")
            if not isinstance(statuses,list) or len(statuses)>25:raise ValueError("Invalid line status")
            note="; ".join(dict.fromkeys(_label(s.get("statusSeverityDescription")) for s in statuses if isinstance(s,dict))) or "Status unavailable"
        else:
            name=_label(item.get("displayName"))
            status=item.get("statusSeverity")
            description=item.get("statusSeverityDescription")
            note=_label(description or status or "Status unavailable",500)
        rows.append(f"{name} · {note}")
    return TravelPreview(kind,(now or datetime.now(timezone.utc)).isoformat(),tuple(sorted(rows)))

class TravelClient:
    def fetch(self,kind,key,id_value="",approved=False):
        if approved is not True:raise PermissionError("Approve individual TfL lookup")
        if kind not in PATHS:raise ValueError("Choose supported transport coverage")
        if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,128}",key):
            raise ValueError("Enter registered TfL application key")
        params={"app_key":key}
        if id_value:
            if not isinstance(id_value,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",id_value):raise ValueError("Invalid application ID")
            params["app_id"]=id_value
        connection=http.client.HTTPSConnection(HOST,timeout=15)
        try:
            connection.request("GET",PATHS[kind]+"?"+urlencode(params),headers={"Accept":"application/json","User-Agent":"ARGUS-Assistant"})
            response=connection.getresponse()
            if response.status!=200:raise RuntimeError(f"TfL data unavailable (HTTP {response.status})")
            raw=response.read(LIMIT+1)
            if len(raw)>LIMIT:raise ValueError("Transport response exceeds limit")
            return parse_status(json.loads(raw),kind)
        finally:connection.close()
