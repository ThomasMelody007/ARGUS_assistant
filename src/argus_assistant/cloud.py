"""Explicit opt-in OpenAI Responses API transport. No tools or automatic context."""
import http.client,json,re
from threading import Event
from .ai import ProviderError,Cancelled

class OpenAIProvider:
    def __init__(self,key,model,timeout=40):
        if not isinstance(key,str) or not 1<=len(key)<=1024 or any(ord(c)<33 or ord(c)>126 for c in key):
            raise ValueError("Invalid API key")
        if not isinstance(model,str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,120}",model):
            raise ValueError("Invalid model ID")
        self._key=key
        self.model=model
        self.timeout=timeout

    def _connection(self):
        return http.client.HTTPSConnection("api.openai.com",timeout=self.timeout)

    def stream(self,prompt,approved=False,cancel=None):
        cancel=cancel or Event()
        if approved is not True:
            raise PermissionError("Cloud processing requires explicit approval")
        if cancel.is_set():
            raise Cancelled("Cancelled")
        if not isinstance(prompt,str) or not 1<=len(prompt)<=8000:
            raise ValueError("Invalid prompt length")
        conn=self._connection()
        try:
            payload=json.dumps({"model":self.model,"input":prompt,"stream":True,"store":False,"max_output_tokens":1024})
            conn.request("POST","/v1/responses",body=payload.encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+self._key})
            response=conn.getresponse()
            if response.status!=200:
                raise ProviderError(f"Cloud provider returned HTTP {response.status}")
            length=0
            data=[]
            while not cancel.is_set():
                raw=response.readline(262145)
                if not raw or len(raw)>262144:
                    raise ProviderError("Interrupted or oversized response stream")
                line=raw.decode("utf-8").rstrip("\r\n")
                if line.startswith("data:"):
                    data.append(line[5:].lstrip(" "))
                    if sum(map(len,data))>262144:
                        raise ProviderError("Oversized response event")
                elif not line and data:
                    event=json.loads("\n".join(data))
                    data.clear()
                    kind=event.get("type")
                    if kind=="response.output_text.delta":
                        delta=event.get("delta")
                        if not isinstance(delta,str):
                            raise ProviderError("Invalid text delta")
                        length+=len(delta)
                        if length>100000:
                            raise ProviderError("Response exceeded size limit")
                        yield delta
                    elif kind=="response.completed":
                        return
                    elif kind in ("response.failed","response.incomplete","error"):
                        raise ProviderError("Cloud response did not complete")
            raise Cancelled("Cancelled")
        except (OSError,ValueError,http.client.HTTPException) as exc:
            raise ProviderError("Cloud connection or response failed") from exc
        finally:
            conn.close()
