"""Optional public-data research with source annotations; no local record sharing."""
from dataclasses import dataclass
from datetime import datetime,timezone
import html,json,http.client
from .cloud import OpenAIProvider
from .ai import ProviderError
from .computer import website_url

@dataclass(frozen=True)
class ResearchResult:
    html_body:str
    citations:int
    retrieved_at:str

def parse_research(response):
    if response.get("status")!="completed":
        raise ProviderError("Research did not complete")
    output=response.get("output",[])
    searched=any(isinstance(item,dict) and item.get("type")=="web_search_call" and item.get("status")=="completed" for item in output)
    if not searched:
        raise ProviderError("Provider did not complete web search")
    parts=[]
    citations=0
    size=0
    for item in output:
        if not isinstance(item,dict) or item.get("type")!="message":
            continue
        for part in item.get("content",[]):
            if part.get("type")!="output_text" or not isinstance(part.get("text"),str):
                continue
            text=part["text"]
            size+=len(text)
            if size>100000:
                raise ProviderError("Research output exceeded limit")
            links=[]
            for annotation in part.get("annotations",[]):
                if not isinstance(annotation,dict) or annotation.get("type")!="url_citation":
                    continue
                start,end=annotation.get("start_index"),annotation.get("end_index")
                if type(start) is not int or type(end) is not int or not 0<=start<end<=len(text):
                    continue
                try:
                    url=website_url(annotation.get("url"))
                except ValueError:
                    continue
                links.append((start,end,url))
            position=0
            fragment=[]
            for start,end,url in sorted(links):
                if start<position:
                    continue
                fragment.append(html.escape(text[position:start]))
                fragment.append(f'<a href="{html.escape(url,quote=True)}">{html.escape(text[start:end])}</a>')
                position=end
                citations+=1
            fragment.append(html.escape(text[position:]))
            parts.append("".join(fragment).replace("\n","<br>"))
    if not parts or not citations:
        raise ProviderError("No valid source citations returned")
    return ResearchResult("<p>"+"</p><p>".join(parts)+"</p>",citations,datetime.now(timezone.utc).isoformat())

class PublicResearch(OpenAIProvider):
    def search(self,query,approved=False):
        if approved is not True:
            raise PermissionError("External research requires individual approval")
        if not isinstance(query,str) or not 1<=len(query.strip())<=2000:
            raise ValueError("Invalid research query")
        conn=self._connection()
        try:
            payload=json.dumps({"model":self.model,"input":query,"store":False,"tools":[{"type":"web_search","search_context_size":"low"}],"max_output_tokens":1500})
            conn.request("POST","/v1/responses",body=payload.encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+self._key})
            response=conn.getresponse()
            if response.status!=200:
                raise ProviderError(f"Research provider returned HTTP {response.status}")
            raw=response.read(2*1024*1024+1)
            if len(raw)>2*1024*1024:
                raise ProviderError("Research response exceeded size limit")
            return parse_research(json.loads(raw))
        except (OSError,ValueError,http.client.HTTPException) as exc:
            raise ProviderError("Research connection or response failed") from exc
        finally:
            conn.close()
