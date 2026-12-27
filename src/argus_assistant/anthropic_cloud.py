"""Optional explicit, text-only Claude Messages API transport."""
import http.client
import json
import re
from threading import Event
from time import monotonic
from .ai import ProviderError, Cancelled

VERSION="2026-10-21"


class CloudRefusal(ProviderError):
    """Provider explicitly refused; UI discards partial text."""


class AnthropicProvider:
    def __init__(self,key,model,timeout=40):
        if not isinstance(key,str) or not 1<=len(key)<=1024 or any(ord(c)<33 or ord(c)>126 for c in key):
            raise ValueError("Invalid API key")
        if not isinstance(model,str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,120}",model):
            raise ValueError("Invalid model ID")
        self._key=key
        self.model=model
        self.timeout=timeout

    def _connection(self):
        return http.client.HTTPSConnection("api.anthropic.com",timeout=self.timeout)

    def stream(self,prompt,approved=False,cancel=None):
        if approved is not True:
            raise PermissionError("Cloud processing requires explicit approval")
        cancel=cancel or Event()
        if cancel.is_set():raise Cancelled("Cancelled")
        if not isinstance(prompt,str) or not 1<=len(prompt)<=8000:
            raise ValueError("Invalid prompt length")
        conn=self._connection()
        try:
            payload={"model":self.model,"messages":[{"role":"user","content":prompt}],
                     "max_tokens":1024,"stream":True}
            conn.request("POST","/v1/messages",body=json.dumps(payload).encode(),
                         headers={"Content-Type":"application/json","Authorization":"Bearer "+self._key,
                                  "anthropic-version":VERSION})
            response=conn.getresponse()
            if response.status!=200:
                raise ProviderError(f"Cloud provider returned HTTP {response.status}")
            data=[]
            total=0
            output=0
            stop_reason=None
            started=monotonic()
            while not cancel.is_set():
                if monotonic()-started>120:raise ProviderError("Cloud response exceeded time limit")
                raw=response.readline(262145)
                total+=len(raw)
                if not raw or len(raw)>262144 or total>2*1024*1024:
                    raise ProviderError("Interrupted or oversized cloud response")
                line=raw.decode("utf-8").rstrip("\r\n")
                if line.startswith("data:"):
                    data.append(line[5:].lstrip(" "))
                    if sum(map(len,data))>262144:
                        raise ProviderError("Oversized cloud response event")
                elif not line and data:
                    event=json.loads("\n".join(data));data.clear()
                    if not isinstance(event,dict):
                        raise ProviderError("Invalid cloud response event")
                    kind=event.get("type")
                    if kind=="content_block_delta":
                        delta=event.get("delta")
                        if not isinstance(delta,dict):
                            raise ProviderError("Invalid cloud response delta")
                        if delta.get("type")=="text_delta":
                            value=delta.get("text")
                            if not isinstance(value,str):
                                raise ProviderError("Invalid cloud text")
                            output+=len(value)
                            if output>100000:
                                raise ProviderError("Cloud text exceeded limit")
                            yield value
                        # Thinking, tool input and unknown non-text deltas are never shown/executed.
                    elif kind=="message_delta":
                        delta=event.get("delta")
                        if not isinstance(delta,dict):raise ProviderError("Invalid message delta")
                        reason=delta.get("stop_reason")
                        if reason is not None:stop_reason=reason
                        if stop_reason=="refusal":raise CloudRefusal("Provider refused request")
                    elif kind=="error":
                        raise ProviderError("Cloud provider stream failed")
                    elif kind=="message_stop":
                        if stop_reason not in ("end_turn","stop_sequence"):
                            raise ProviderError("Cloud response incomplete or unsupported stop reason")
                        return
            raise Cancelled("Cancelled")
        except (OSError,ValueError,http.client.HTTPException) as exc:
            raise ProviderError("Cloud connection or response failed") from exc
        finally:
            conn.close()
