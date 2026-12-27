"""Read-only Met Office RSS headlines with direct official links."""
from dataclasses import dataclass
from datetime import datetime,timezone
from urllib.parse import urlsplit,urljoin
import http.client
import xml.etree.ElementTree as ET
from .osiris import IntelligenceUnavailable

HOST="weather.metoffice.gov.uk"
REGIONS={"United Kingdom":"UK","Yorkshire & Humber":"yh"}
LIMIT=512*1024
OFFICIAL={"weather.metoffice.gov.uk","www.metoffice.gov.uk","metoffice.gov.uk"}
GUIDE="https://weather.metoffice.gov.uk/guides/rss"
WARNINGS="https://weather.metoffice.gov.uk/warnings-and-advice/uk-warnings"

@dataclass(frozen=True)
class WarningEntry:
    title:str
    url:str

@dataclass(frozen=True)
class WarningsFeed:
    region:str
    retrieved_at:str
    entries:tuple[WarningEntry,...]

def official_link(value):
    try:
        url=urlsplit(value)
        if (url.scheme!="https" or url.hostname not in OFFICIAL or url.username or url.password
                or url.port not in (None,443) or not url.path.startswith("/") or len(value)>2000
                or any(ord(c)<33 for c in value)):
            raise ValueError("Not a direct official HTTPS link.")
    except (ValueError,TypeError,AttributeError) as exc:
        raise ValueError("Not a direct official HTTPS link.") from exc
    return value

def parse_warning_feed(payload,region,now=None):
    if region not in REGIONS or len(payload)>LIMIT:raise ValueError("Unsupported or oversized warning feed.")
    text=payload.decode("utf-8-sig")
    if "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper() or "\x00" in text:
        raise ValueError("Unsafe XML declaration.")
    root=ET.fromstring(text)
    if root.tag!="rss":raise ValueError("Expected RSS.")
    channel=root.find("channel")
    if channel is None or not (channel.findtext("title") or "").strip():raise ValueError("Missing RSS channel.")
    items=channel.findall("item")
    if len(items)>100:raise ValueError("Warning item limit exceeded.")
    entries=[]
    for item in items:
        title=(item.findtext("title") or "").strip()
        link=(item.findtext("link") or "").strip()
        if not title or len(title)>500:raise ValueError("Invalid feed title.")
        entries.append(WarningEntry(title,official_link(link)))
    now=now or datetime.now(timezone.utc)
    return WarningsFeed(region,now.isoformat(),tuple(entries))

class UKWarningClient:
    def fetch(self,region,approved=False):
        if approved is not True:raise PermissionError("Individual public-feed approval required.")
        if region not in REGIONS:raise ValueError("Choose a listed warning feed.")
        url="https://"+HOST+"/public/data/PWSCache/WarningsRSS/Region/"+REGIONS[region]
        for _ in range(4):
            parts=urlsplit(official_link(url))
            connection=http.client.HTTPSConnection(parts.hostname,timeout=15)
            try:
                target=parts.path+("?" + parts.query if parts.query else "")
                connection.request("GET",target,headers={"Accept":"application/rss+xml, application/xml, text/xml","User-Agent":"ARGUS-Assistant"})
                response=connection.getresponse()
                if response.status in (301,302,303,307,308):
                    location=response.getheader("Location")
                    if not location:raise IntelligenceUnavailable("Met Office RSS redirect missing location.")
                    url=official_link(urljoin(url,location))
                    continue
                if response.status!=200:raise IntelligenceUnavailable(f"Met Office RSS unavailable (HTTP {response.status}).")
                return parse_warning_feed(response.read(LIMIT+1),region)
            except (ET.ParseError,ValueError,UnicodeError,OSError,http.client.HTTPException) as exc:
                raise IntelligenceUnavailable("Met Office RSS unreachable or invalid.") from exc
            finally:
                connection.close()
        raise IntelligenceUnavailable("Met Office RSS redirect limit exceeded.")
