"""Topic-selected GOV.UK official news metadata, not a general media feed."""
from dataclasses import dataclass
from datetime import datetime,timezone
from urllib.parse import urlencode
import http.client,json,re

HOST="www.gov.uk"
TOPICS={"All government announcements":"","Cyber security":"cyber security","Technology":"technology","Economy":"economy","Education":"education","Transport":"transport","Health":"health"}
LIMIT=512*1024
ATTRIBUTION="Source: GOV.UK · Crown copyright, Open Government Licence v3.0, except where otherwise stated. https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"

@dataclass(frozen=True)
class Headline:
    title:str
    url:str
    timestamp:str

@dataclass(frozen=True)
class NewsPreview:
    topic:str
    retrieved_at:str
    headlines:tuple
    total:int

    def summary(self,now=None,compact=False):
        now=now or datetime.now(timezone.utc)
        age=(now-datetime.fromisoformat(self.retrieved_at)).total_seconds()
        if not 0<=age<=3600:return f"GOV.UK news ({self.topic}): stored preview expired; approve a fresh lookup."
        lines=[f"GOV.UK official announcements · {self.topic} · collected {self.retrieved_at}",
               f"{len(self.headlines)} returned of {self.total} matching search results; not all news."]
        for row in self.headlines[:3 if compact else 10]:
            lines.append(f"• {row.timestamp} · {row.title}\n  {row.url}")
        if not self.headlines:lines.append("No matching announcements returned.")
        lines.append(ATTRIBUTION)
        return "\n".join(lines)

def parse_news(data,topic,now=None):
    if topic not in TOPICS or not isinstance(data,dict) or not isinstance(data.get("results"),list) or len(data["results"])>10:
        raise ValueError("Invalid news result")
    total=data.get("total")
    if type(total) is not int or total<len(data["results"]):raise ValueError("Invalid search result count")
    now=now or datetime.now(timezone.utc)
    rows=[]
    seen=set()
    for item in data["results"]:
        if not isinstance(item,dict) or item.get("content_store_document_type") not in ("press_release","news_story"):
            raise ValueError("Unexpected document type")
        link=item.get("link")
        if not isinstance(link,str) or not re.fullmatch(r"/government/news/[a-zA-Z0-9][a-zA-Z0-9_-]{0,400}",link):
            raise ValueError("Unexpected official headline path")
        title=item.get("title")
        if not isinstance(title,str) or not title.strip() or len(title)>500:raise ValueError("Invalid headline")
        date=datetime.fromisoformat(item["public_timestamp"].replace("Z","+00:00"))
        if date.utcoffset() is None or date>now:raise ValueError("Invalid public timestamp")
        if link not in seen:
            seen.add(link)
            rows.append(Headline(" ".join(title.split()),"https://"+HOST+link,date.astimezone(timezone.utc).isoformat()))
    return NewsPreview(topic,now.isoformat(),tuple(rows),total)

class NewsClient:
    def fetch(self,topic,approved=False):
        if approved is not True:raise PermissionError("Individual news lookup approval required")
        if topic not in TOPICS:raise ValueError("Select a listed topic")
        query={"count":10,"order":"-public_timestamp","filter_content_store_document_type":["press_release","news_story"],"fields":"title,link,public_timestamp,content_store_document_type"}
        if TOPICS[topic]:query["q"]=TOPICS[topic]
        connection=http.client.HTTPSConnection(HOST,timeout=15)
        try:
            connection.request("GET","/api/search.json?"+urlencode(query,doseq=True),headers={"Accept":"application/json","User-Agent":"ARGUS-Assistant"})
            response=connection.getresponse()
            if response.status!=200:raise RuntimeError(f"GOV.UK announcements unavailable (HTTP {response.status}).")
            payload=response.read(LIMIT+1)
            if len(payload)>LIMIT:raise ValueError("News page exceeds limit")
            return parse_news(json.loads(payload),topic)
        finally:
            connection.close()
