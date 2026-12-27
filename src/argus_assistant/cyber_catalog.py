"""Aggregate CISA KEV catalog monitoring for defensive patch prioritisation."""
from dataclasses import dataclass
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
    def _read(self,*,approved=False):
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
            return json.loads(payload)
        except (ValueError,TypeError,KeyError,OSError,http.client.HTTPException) as exc:
            raise IntelligenceUnavailable("CISA catalog unreachable or invalid") from exc
        finally:
            connection.close()


    def fetch(self,*,approved=False):
        try:return parse_catalog(self._read(approved=approved))
        except (ValueError,TypeError,KeyError) as exc:
            raise IntelligenceUnavailable("CISA catalog invalid") from exc

    def details(self,*,approved=False):
        try:return parse_details(self._read(approved=approved))
        except (ValueError,TypeError,KeyError) as exc:
            raise IntelligenceUnavailable("CISA catalog invalid") from exc


@dataclass(frozen=True)
class CatalogEntry:
    ident:str
    vendor:str
    product:str
    added:str
    remediation:str
    due:str
    ransomware:str


@dataclass(frozen=True)
class CatalogDetails:
    rows:tuple
    provider_at:str
    retrieved_at:str
    quality:str


def parse_details(data,now=None):
    observations=parse_catalog(data,now)
    def text(row,key,limit=200):
        value=row.get(key)
        return value.strip()[:limit] if isinstance(value,str) and value.strip() else "Not reported"
    rows=[]
    for row in data["vulnerabilities"]:
        due=text(row,"dueDate",10)
        if due!="Not reported":
            try:date.fromisoformat(due)
            except ValueError:due="Not reported"
        ransomware=text(row,"knownRansomwareCampaignUse",60)
        rows.append(CatalogEntry(row["cveID"],text(row,"vendorProject"),text(row,"product"),
                    row["dateAdded"],text(row,"requiredAction",1000),due,ransomware))
    rows.sort(key=lambda r:(r.added,r.ident),reverse=True)
    first=observations[0]
    return CatalogDetails(tuple(rows),first.provider_at,first.retrieved_at,first.quality)


def filter_catalog(snapshot,query):
    if not isinstance(query,str) or len(query)>120:raise ValueError("Enter up to 120 characters.")
    terms=query.casefold().split()
    return tuple(r for r in snapshot.rows if all(t in " ".join((r.ident,r.vendor,r.product)).casefold() for t in terms))
