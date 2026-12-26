"""Aggregate CISA KEV catalog monitoring for defensive patch prioritisation."""
from datetime import datetime, timezone, date, timedelta
import http.client
import json
import re
from .osiris import Observation, IntelligenceUnavailable

HOST="raw.githubusercontent.com"
PATH="/cisagov/kev-data/develop/known_exploited_vulnerabilities.json"
SOURCE="https://"+HOST+PATH


def parse_catalog(data, now=None):
    now=now or datetime.now(timezone.utc)
    if not isinstance(data,dict) or not isinstance(data.get("catalogVersion"),str):
        raise ValueError("Invalid KEV catalog")
    rows=data.get("vulnerabilities")
    if not isinstance(rows,list) or type(data.get("count")) is not int or len(rows)!=data["count"]:
        raise ValueError("Inconsistent KEV catalog count")
    release=data.get("dateReleased")
    if not isinstance(release,str):
        raise ValueError("Missing KEV release time")
    released=datetime.fromisoformat(release.replace("Z","+00:00"))
    if released.tzinfo is None:
        raise ValueError("Missing KEV release timezone")
    released=released.astimezone(timezone.utc)
    ids=set()
    recent=0
    first=now.date()-timedelta(days=6)
    for row in rows:
        if not isinstance(row,dict):
            raise ValueError("Invalid KEV entry")
        ident=row.get("cveID")
        if not isinstance(ident,str) or not re.fullmatch(r"CVE-[0-9]{4}-[0-9]{4,19}",ident) or ident in ids:
            raise ValueError("Invalid or duplicate catalog identifier")
        ids.add(ident)
        added=date.fromisoformat(row["dateAdded"])
        if first<=added<=now.date():
            recent+=1
    quality="CISA catalog release · not attack telemetry"
    age=(now-released).total_seconds()
    if age>14*86400 or age< -300:
        quality="Old release or clock mismatch · not attack telemetry"
    return [Observation(metric,value,now.isoformat(),released.isoformat(),SOURCE,quality)
            for metric,value in (("CISA KEV catalog entries",len(rows)),("CISA KEV additions (7 calendar days)",recent))]


class CyberCatalogClient:
    def fetch(self,*,approved=False):
        if approved is not True:
            raise PermissionError("Public catalog lookup requires approval")
        connection=http.client.HTTPSConnection(HOST,timeout=15)
        try:
            connection.request("GET",PATH,headers={"Accept":"application/json","User-Agent":"ARGUS-Assistant"})
            response=connection.getresponse()
            if response.status!=200:
                raise IntelligenceUnavailable("CISA catalog unavailable")
            limit=8*1024*1024
            payload=response.read(limit+1)
            if len(payload)>limit:
                raise IntelligenceUnavailable("CISA catalog exceeded response limit")
            return parse_catalog(json.loads(payload))
        except (ValueError,TypeError,KeyError,OSError,http.client.HTTPException) as exc:
            raise IntelligenceUnavailable("CISA catalog unreachable or invalid") from exc
        finally:
            connection.close()
