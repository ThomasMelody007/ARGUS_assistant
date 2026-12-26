"""Aggregate OSIRIS read-only integration; no individual tracking data retained."""
from dataclasses import dataclass
from datetime import datetime, timezone
import http.client
import json
import sqlite3
from urllib.parse import urlparse

class IntelligenceUnavailable(RuntimeError):
    pass

@dataclass(frozen=True)
class Observation:
    metric: str
    count: int
    retrieved_at: str
    provider_at: str | None
    source: str
    quality: str

class Osiris:
    HOSTS = {"osirisai.live","www.osirisai.live"}
    def __init__(self, origin="https://www.osirisai.live", timeout=20):
        address = urlparse(origin)
        if address.username or address.password or address.query or address.fragment or address.path not in ("","/"):
            raise ValueError("Enter an OSIRIS origin only")
        if address.scheme == "https" and address.hostname in self.HOSTS and address.port in (None,443):
            self.host = address.hostname
            self.port = 443
            self.secure = True
        elif address.scheme == "http" and address.hostname in ("127.0.0.1","localhost"):
            self.host = "127.0.0.1"
            self.port = address.port or 3000
            self.secure = False
        else:
            raise ValueError("Use hosted OSIRIS HTTPS or a loopback self-hosted instance")
        self.origin = ("https://" if self.secure else "http://") + self.host + ("" if self.secure else f":{self.port}")
        self.timeout = timeout

    def _get(self, endpoint):
        if endpoint not in ("/api/stats","/api/flights","/api/maritime"):
            raise ValueError("Unsupported aggregate feed")
        connection = (http.client.HTTPSConnection if self.secure else http.client.HTTPConnection)(self.host,self.port,timeout=self.timeout)
        try:
            connection.request("GET",endpoint,headers={"Accept":"application/json","User-Agent":"ARGUS-Assistant"})
            response = connection.getresponse()
            if response.status != 200:
                raise IntelligenceUnavailable(f"OSIRIS returned HTTP {response.status}")
            limit = 24*1024*1024
            raw = response.read(limit+1)
            if len(raw)>limit:
                raise IntelligenceUnavailable("OSIRIS response exceeded size limit")
            data = json.loads(raw)
            if not isinstance(data,dict) or data.get("error"):
                raise IntelligenceUnavailable("OSIRIS data unavailable")
            return data
        except (OSError, ValueError, http.client.HTTPException) as exc:
            raise IntelligenceUnavailable("OSIRIS could not be reached or returned invalid data") from exc
        finally:
            connection.close()

    def _observations(self,data,endpoint,counts):
        now = datetime.now(timezone.utc)
        timestamp = data.get("timestamp")
        source_time = None
        if isinstance(timestamp,str):
            try:
                converted = datetime.fromisoformat(timestamp.replace("Z","+00:00"))
                if converted.tzinfo is not None:
                    source_time = converted.astimezone(timezone.utc)
            except ValueError:
                pass
        quality = "Provider-reported; coverage unverified"
        if source_time is None:
            quality = "Provider timestamp unavailable"
        elif abs((now-source_time).total_seconds())>300 or "stale" in str(data.get("source","")).casefold():
            quality = "Stale or clock mismatch"
        return [Observation(name,count,now.isoformat(),source_time.isoformat() if source_time else None,
                            self.origin+endpoint,quality) for name,count in counts.items()
                if type(count) is int and count>=0]

    def stats(self):
        d = self._get("/api/stats")
        stats = d.get("stats")
        if not isinstance(stats,dict):
            raise IntelligenceUnavailable("Aggregate statistics unavailable")
        names = {"flights":"Reported aircraft","sats":"Reported satellites","weather":"Weather events","incidents":"Reported incidents"}
        return self._observations(d,"/api/stats",{label:stats.get(key) for key,label in names.items()})

    def commercial(self):
        d = self._get("/api/flights")
        flights = d.get("commercial_flights")
        if not isinstance(flights,list):
            raise IntelligenceUnavailable("Commercial aircraft data unavailable")
        return self._observations(d,"/api/flights",{"Commercial aircraft":len(flights)})

    def maritime(self):
        d = self._get("/api/maritime")
        counts = {"Reported vessels":d.get("total_ships"),"Reported ports":d.get("total_ports")}
        return self._observations(d,"/api/maritime",counts)

class ObservationStore:
    def __init__(self,path):
        self.path = path
    def append(self,observations):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        con = sqlite3.connect(self.path)
        try:
            with con:
                con.execute("CREATE TABLE IF NOT EXISTS observations (metric TEXT, count INTEGER, retrieved_at TEXT, provider_at TEXT, source TEXT, quality TEXT)")
                con.executemany("INSERT INTO observations VALUES (?,?,?,?,?,?)",
                                [(o.metric,o.count,o.retrieved_at,o.provider_at,o.source,o.quality) for o in observations])
        finally:
            con.close()
    def history(self,metric,limit=100,source=None):
        if not self.path.exists():
            return []
        con = sqlite3.connect(self.path)
        try:
            limit=min(max(int(limit),1),10000)
            if source is None:
                rows=con.execute("SELECT metric,count,retrieved_at,provider_at,source,quality FROM observations WHERE metric=? ORDER BY retrieved_at DESC,rowid DESC LIMIT ?",(metric,limit)).fetchall()
            else:
                rows=con.execute("SELECT metric,count,retrieved_at,provider_at,source,quality FROM observations WHERE metric=? AND source=? ORDER BY retrieved_at DESC,rowid DESC LIMIT ?",(metric,source,limit)).fetchall()
            return [Observation(*row) for row in rows]
        finally:
            con.close()

    def latest(self, limit=20):
        """Most recent recorded observation for each metric and source, not a live query."""
        if not self.path.exists():
            return []
        con = sqlite3.connect(self.path)
        try:
            rows=con.execute("""
                SELECT metric,count,retrieved_at,provider_at,source,quality FROM (
                    SELECT *, ROW_NUMBER() OVER (
                        PARTITION BY metric,source ORDER BY retrieved_at DESC,rowid DESC
                    ) AS ranked FROM observations
                ) WHERE ranked=1 ORDER BY retrieved_at DESC,metric,source LIMIT ?
                """,(min(max(int(limit),1),100),)).fetchall()
            return [Observation(*row) for row in rows]
        finally:
            con.close()
