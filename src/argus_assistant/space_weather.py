"""NOAA SWPC observed planetary Kp snapshots (3-hour product)."""
from dataclasses import dataclass
from datetime import datetime,timezone,timedelta
import http.client,json,math
from .osiris import IntelligenceUnavailable

HOST="services.swpc.noaa.gov"
PATH="/products/noaa-planetary-k-index.json"
SOURCE="https://"+HOST+PATH
PRODUCT="https://www.spaceweather.gov/products/planetary-k-index"
LIMIT=256*1024

@dataclass(frozen=True)
class KpReading:
    period_at:str
    kp:float
    stations:int

@dataclass(frozen=True)
class SpaceWeather:
    retrieved_at:str
    readings:tuple[KpReading,...]
    quality:str

def parse_kp(data,now=None):
    now=now or datetime.now(timezone.utc)
    if not isinstance(data,list) or not 1<=len(data)<=1000:raise ValueError("Invalid Kp payload.")
    records={}
    for item in data:
        if not isinstance(item,dict):raise ValueError("Invalid Kp reading.")
        at=datetime.fromisoformat(item["time_tag"].replace("Z","+00:00"))
        # NOAA's published JSON uses unqualified UTC time tags.
        if at.tzinfo is None:at=at.replace(tzinfo=timezone.utc)
        at=at.astimezone(timezone.utc)
        if at.minute or at.second or at.microsecond or at.hour%3 or at>now+timedelta(minutes=5):
            raise ValueError("Invalid three-hour NOAA timestamp.")
        kp=item["Kp"];stations=item["station_count"]
        if type(kp) not in (int,float) or not math.isfinite(kp) or not 0<=kp<=9 or type(stations) is not int or not 1<=stations<=100:
            raise ValueError("Invalid Kp value or station count.")
        if at in records:raise ValueError("Duplicate Kp period.")
        records[at]=KpReading(at.isoformat(),float(kp),stations)
    latest=max(records)
    quality="Latest published estimate" if now-latest<=timedelta(hours=6) else "Stale published estimate (over 6 hours old)"
    return SpaceWeather(now.isoformat(),tuple(records[t] for t in sorted(records)[-24:]),quality)

class SpaceWeatherClient:
    def fetch(self,approved=False):
        if approved is not True:raise PermissionError("Public space-weather request requires approval.")
        connection=http.client.HTTPSConnection(HOST,timeout=15)
        try:
            connection.request("GET",PATH,headers={"Accept":"application/json","User-Agent":"ARGUS-Assistant"})
            response=connection.getresponse()
            if response.status!=200:raise IntelligenceUnavailable(f"NOAA Kp unavailable (HTTP {response.status}).")
            raw=response.read(LIMIT+1)
            if len(raw)>LIMIT:raise IntelligenceUnavailable("NOAA Kp response exceeded limit.")
            return parse_kp(json.loads(raw))
        except (ValueError,TypeError,KeyError,AttributeError,OSError,http.client.HTTPException) as exc:
            raise IntelligenceUnavailable("NOAA Kp unreachable or invalid.") from exc
        finally:
            connection.close()
