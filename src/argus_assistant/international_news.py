"""GDELT article metadata for broad predefined topics. No publisher pages fetched."""
from dataclasses import dataclass
from datetime import datetime, timezone
import http.client
import json
import re
from .council_news import CouncilClient, TOPIC as COUNCIL_TOPIC
from urllib.parse import urlencode, urlsplit

HOST="api.gdeltproject.org"
PATH="/api/v2/doc/doc"
LIMIT=512*1024
MAX_ARTICLES=20
ATTRIBUTION="Index: The GDELT Project · https://www.gdeltproject.org/ · publisher titles and links; not verified reporting."
TOPICS={
    "Economy and markets":'("economic growth" OR "interest rates" OR "stock market")',
    "Trade and supply chains":'("global trade" OR "supply chain" OR "shipping costs")',
    "Energy and commodities":'("oil prices" OR "energy prices" OR "commodity prices")',
    "Technology and innovation":'("artificial intelligence" OR "semiconductor industry")',
    "Climate and weather":'("climate change" OR "extreme weather")',
    "International diplomacy":'("international diplomacy" OR "trade negotiations")',
}


def publisher_url(value):
    if not isinstance(value,str) or not 1<=len(value)<=2000 or any(not 33<=ord(c)<=126 or c in '<>"' for c in value) or "\\" in value:
        raise ValueError("Unsafe publisher link")
    parts=urlsplit(value)
    host=parts.hostname or ""
    if (parts.scheme!="https" or parts.username or parts.password or parts.port not in (None,443)
            or not re.fullmatch(r"(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}",host)
            or host.endswith((".local",".localhost",".internal",".test",".example",".invalid",".onion"))
            or not parts.path or parts.netloc.lower() not in (host.lower(),host.lower()+":443")):
        raise ValueError("Unsupported publisher link")
    return value


@dataclass(frozen=True)
class ArticleMetadata:
    title:str
    url:str
    indexed_at:str
    publisher:str
    country:str
    language:str


@dataclass(frozen=True)
class InternationalPreview:
    topic:str
    retrieved_at:str
    headlines:tuple[ArticleMetadata,...]
    omitted:int

    def summary(self,now=None,compact=False):
        now=now or datetime.now(timezone.utc)
        age=(now-datetime.fromisoformat(self.retrieved_at)).total_seconds()
        if not 0<=age<=3600:
            return f"GDELT {self.topic}: preview expired. Approve a new lookup."
        lines=[f"International coverage · {self.topic} · collected {self.retrieved_at}",
               f"{len(self.headlines)} retained results · {self.omitted} omitted · capped {MAX_ARTICLES}; not a comprehensive news inventory."]
        for row in self.headlines[:3 if compact else 10]:
            lines.append(f"• {row.title} · {row.publisher} · indexed {row.indexed_at}\n  {row.url}")
        if not self.headlines:lines.append("No supported article links returned.")
        lines.append(ATTRIBUTION)
        return "\n".join(lines)


def _text(value,limit):
    if not isinstance(value,str) or not value.strip() or len(value)>limit or any(ord(c)<32 and c not in "\t\r\n" for c in value):
        raise ValueError("Unsupported news metadata")
    return " ".join(value.split())


def parse_articles(data,topic,now=None):
    if topic not in TOPICS or not isinstance(data,dict) or not isinstance(data.get("articles"),list) or len(data["articles"])>MAX_ARTICLES:
        raise ValueError("Invalid GDELT response")
    now=now or datetime.now(timezone.utc)
    rows=[]
    seen=set()
    for item in data["articles"]:
        try:
            if not isinstance(item,dict):raise ValueError("Invalid article")
            link=publisher_url(item.get("url"))
            stamp=datetime.strptime(item["seendate"],"%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            if not 0<=(now-stamp).total_seconds()<=48*3600 or link in seen:
                continue
            country=_text(item.get("sourcecountry") or "Not supplied",100)
            language=_text(item.get("language") or "Not supplied",80)
            title=_text(item.get("title"),500)
        except (KeyError,ValueError,TypeError):
            continue
        seen.add(link)
        rows.append(ArticleMetadata(title,link,stamp.isoformat(),urlsplit(link).hostname,country,language))
    return InternationalPreview(topic,now.isoformat(),tuple(sorted(rows,key=lambda r:r.indexed_at,reverse=True)),len(data["articles"])-len(rows))


class InternationalNewsClient:
    def fetch(self,topic,*,approved=False):
        if approved is not True:raise PermissionError("Explicit international news request approval required")
        if topic == COUNCIL_TOPIC:return CouncilClient().fetch(approved=True)
        if topic not in TOPICS:raise ValueError("Select a fixed public topic")
        query=urlencode({"query":TOPICS[topic],"mode":"ArtList","format":"json","maxrecords":MAX_ARTICLES,"timespan":"24h","sort":"DateDesc"})
        connection=http.client.HTTPSConnection(HOST,timeout=20)
        try:
            connection.request("GET",PATH+"?"+query,headers={"Accept":"application/json","User-Agent":"ARGUS-Assistant"})
            response=connection.getresponse()
            if response.status!=200:
                raise RuntimeError(f"GDELT news unavailable (HTTP {response.status})")
            raw=response.read(LIMIT+1)
            if len(raw)>LIMIT:raise ValueError("GDELT response too large")
            return parse_articles(json.loads(raw),topic)
        finally:
            connection.close()
