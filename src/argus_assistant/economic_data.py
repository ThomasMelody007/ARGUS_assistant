"""Read-only ONS published macroeconomic releases, preserving release vintage."""
from dataclasses import dataclass
from datetime import datetime,timezone,date
from decimal import Decimal,InvalidOperation
from pathlib import Path
import http.client,json,re,sqlite3

HOST="www.ons.gov.uk"
SERIES={
    "CPI":("D7G7","UK CPI annual inflation","months","/economy/inflationandpriceindices/timeseries/d7g7/mm23/data"),
    "GDP":("IHYQ","UK real GDP quarter-on-quarter growth","quarters","/economy/grossdomesticproductgdp/timeseries/ihyq/ukea/data"),
    "ENERGY_CPI":("D7GT","UK electricity, gas and other fuels CPI annual rate","months","/economy/inflationandpriceindices/timeseries/d7gt/mm23/data"),
    "UNEMPLOYMENT":("MGSX","UK unemployment rate (16+, seasonally adjusted, quarterly)","quarters","/employmentandlabourmarket/peoplenotinwork/unemployment/timeseries/mgsx/lms/data"),
}
MONTHS=("JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC")
ATTRIBUTION="Source: Office for National Statistics (ONS), Open Government Licence v3.0."

@dataclass(frozen=True)
class EconomicPoint:
    series: str
    label: str
    period: str
    value: str
    release_at: str
    retrieved_at: str
    source: str

def parse_series(key,data,now=None):
    code,label,frequency,path=SERIES[key]
    now=now or datetime.now(timezone.utc)
    if now.tzinfo is None:raise ValueError("Retrieval time must include timezone")
    description=data.get("description")
    if not isinstance(description,dict) or str(description.get("cdid","")).upper()!=code or description.get("unit")!="%":
        raise ValueError("Unexpected ONS series identity or unit")
    release=datetime.fromisoformat(description["releaseDate"].replace("Z","+00:00"))
    if release.tzinfo is None or release>now:
        raise ValueError("ONS release timestamp invalid or in the future")
    records=data.get(frequency)
    if not isinstance(records,list) or len(records)>5000:
        raise ValueError("ONS period list invalid")
    parsed={}
    for row in records:
        if not isinstance(row,dict):continue
        period=str(row.get("label") or row.get("date") or "").strip().upper()
        match=re.fullmatch(r"(\d{4})\s+([A-Z]{3}|Q[1-4])",period)
        if not match:continue
        year,part=int(match[1]),match[2]
        if frequency=="months" and part in MONTHS:
            ordinal=MONTHS.index(part)+1
        elif frequency=="quarters" and part.startswith("Q"):
            ordinal=int(part[1])*3
        else:continue
        if year<1900 or date(year,ordinal,1)>now.date() or date(year,ordinal,1)>release.date():continue
        try:value=Decimal(str(row.get("value")))
        except (InvalidOperation,ValueError):continue
        if not value.is_finite() or abs(value)>1000:continue
        identity=(year,ordinal)
        if identity in parsed:raise ValueError("Duplicate ONS period")
        parsed[identity]=EconomicPoint(key,label,period,str(value),release.astimezone(timezone.utc).isoformat(),now.astimezone(timezone.utc).isoformat(),"https://"+HOST+path)
    if not parsed:raise ValueError("No valid published economic periods")
    return [parsed[identity] for identity in sorted(parsed)[-24:]]

class EconomicClient:
    def __init__(self,timeout=20):self.timeout=timeout
    def fetch(self,key,approved=False):
        if approved is not True:raise PermissionError("Explicit public ONS collection approval required")
        if key not in SERIES:raise ValueError("Unsupported ONS series")
        connection=http.client.HTTPSConnection(HOST,timeout=self.timeout)
        try:
            connection.request("GET",SERIES[key][3],headers={"Accept":"application/json","User-Agent":"ARGUS-Assistant"})
            response=connection.getresponse()
            if response.status!=200:raise RuntimeError(f"ONS returned HTTP {response.status}")
            raw=response.read(3*1024*1024+1)
            if len(raw)>3*1024*1024:raise ValueError("ONS data exceeds response limit")
            data=json.loads(raw)
            if not isinstance(data,dict):raise ValueError("Invalid ONS data")
            return parse_series(key,data)
        finally:
            connection.close()

class EconomicStore:
    def __init__(self,path):self.path=Path(path)
    def append(self,rows):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        con=sqlite3.connect(self.path)
        try:
            with con:
                con.execute("CREATE TABLE IF NOT EXISTS economic (series TEXT,label TEXT,period TEXT,value TEXT,release_at TEXT,retrieved_at TEXT,source TEXT,PRIMARY KEY(series,period,release_at,retrieved_at))")
                con.executemany("INSERT OR IGNORE INTO economic VALUES (?,?,?,?,?,?,?)",[(r.series,r.label,r.period,r.value,r.release_at,r.retrieved_at,r.source) for r in rows])
        finally:con.close()

    def latest_release(self,key):
        if key not in SERIES:raise ValueError("Unsupported ONS series")
        if not self.path.exists():return []
        con=sqlite3.connect(self.path)
        try:
            rows=con.execute("SELECT series,label,period,value,release_at,retrieved_at,source FROM economic WHERE series=? AND release_at=(SELECT MAX(release_at) FROM economic WHERE series=?) AND retrieved_at=(SELECT MAX(retrieved_at) FROM economic WHERE series=? AND release_at=(SELECT MAX(release_at) FROM economic WHERE series=?)) ORDER BY rowid DESC LIMIT 24",(key,key,key,key)).fetchall()
            return [EconomicPoint(*row) for row in rows]
        finally:con.close()
