"""Local-only Ollama transport. No tool execution or external HTTP forwarding."""
import http.client
import json
import re
from threading import Event

class ProviderError(RuntimeError):
    pass

class Cancelled(ProviderError):
    pass

def local_model(entry):
    name = entry.get("name", "")
    return (isinstance(name, str) and bool(name) and not name.lower().endswith("-cloud")
            and ":cloud" not in name.lower() and not entry.get("remote_host")
            and not entry.get("remote_model") and isinstance(entry.get("size"), int)
            and entry["size"] > 0)

class Ollama:
    def __init__(self, port=11434, timeout=30):
        if not isinstance(port, int) or not 1 <= port <= 65535:
            raise ValueError("Invalid local port")
        self.port, self.timeout = port, timeout

    def _connection(self):
        # Fixed loopback address; no proxies or redirects.
        return http.client.HTTPConnection("127.0.0.1", self.port, timeout=self.timeout)

    @staticmethod
    def _check(response):
        if response.status != 200:
            raise ProviderError(f"Ollama returned HTTP {response.status}")

    def catalog(self):
        conn = self._connection()
        try:
            conn.request("GET", "/api/tags")
            response = conn.getresponse()
            self._check(response)
            raw = response.read(1024 * 1024 + 1)
            if len(raw) > 1024 * 1024:
                raise ProviderError("Model list exceeded limit")
            result = json.loads(raw)
            catalog=[]
            for m in result.get("models",[]):
                if not isinstance(m,dict) or not local_model(m):continue
                row={"name":m["name"],"size":m["size"]}
                digest=m.get("digest")
                if isinstance(digest,str) and re.fullmatch(r"(?:sha256:)?[0-9a-fA-F]{64}",digest):
                    row["digest"]=digest.lower()
                details=m.get("details")
                if isinstance(details,dict) and isinstance(details.get("family"),str):
                    row["family"]=details["family"][:80]
                catalog.append(row)
            return catalog
        except (OSError, ValueError, http.client.HTTPException) as exc:
            raise ProviderError("Local Ollama is unavailable or returned invalid data") from exc
        finally:
            conn.close()

    def models(self):
        return [item["name"] for item in self.catalog()]

    def stream(self, model, messages, cancel=None):
        cancel = cancel or Event()
        if cancel.is_set():
            raise Cancelled("Cancelled")
        if model not in self.models():
            raise ProviderError("Selected model is not an installed local model")
        if not isinstance(messages, list) or not messages or len(messages) > 40:
            raise ValueError("Conversation must contain 1–40 messages")
        for msg in messages:
            if msg.get("role") not in ("user", "assistant") or not isinstance(msg.get("content"), str):
                raise ValueError("Invalid message")
        if sum(len(m["content"]) for m in messages) > 24000:
            raise ValueError("Conversation context is too large")
        conn = self._connection()
        try:
            payload = json.dumps({"model": model, "messages": messages, "stream": True,
                                  "options": {"num_ctx": 4096, "num_predict": 1024}}).encode()
            conn.request("POST", "/api/chat", body=payload, headers={"Content-Type": "application/json"})
            response = conn.getresponse()
            self._check(response)
            length = 0
            while not cancel.is_set():
                line = response.readline(1024 * 1024 + 1)
                if not line:
                    raise ProviderError("Ollama stream ended without completion")
                if len(line) > 1024 * 1024:
                    raise ProviderError("Response chunk too large")
                obj = json.loads(line)
                if obj.get("error"):
                    raise ProviderError("Ollama could not generate the response")
                content = obj.get("message", {}).get("content", "")
                if not isinstance(content, str):
                    raise ProviderError("Invalid response content")
                length += len(content)
                if length > 100000:
                    raise ProviderError("Response exceeded size limit")
                if content:
                    yield content
                if obj.get("done") is True:
                    return
            raise Cancelled("Cancelled")
        except (OSError, ValueError, http.client.HTTPException) as exc:
            raise ProviderError("Local Ollama connection or response failed") from exc
        finally:
            conn.close()
