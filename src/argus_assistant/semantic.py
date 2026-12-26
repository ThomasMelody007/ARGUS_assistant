"""Bounded on-device semantic ranking using installed local Ollama embeddings."""
import json,math,http.client
from .ai import Ollama,ProviderError

def vectors(data,count):
    rows=data.get("embeddings")
    if not isinstance(rows,list) or len(rows)!=count:
        raise ValueError("Invalid embedding count")
    result=[]
    dimension=None
    for row in rows:
        if not isinstance(row,list) or not 1<=len(row)<=4096 or (dimension is not None and len(row)!=dimension):
            raise ValueError("Invalid embedding dimension")
        if any(type(v) not in (float,int) or not math.isfinite(v) or abs(v)>1e6 for v in row):
            raise ValueError("Invalid embedding value")
        norm=math.sqrt(sum(v*v for v in row))
        if norm<=0:
            raise ValueError("Empty embedding")
        dimension=len(row)
        result.append(tuple(v/norm for v in row))
    return result

class LocalEmbeddings(Ollama):
    def embed(self,model,inputs):
        if not isinstance(inputs,list) or not 1<=len(inputs)<=16 or any(not isinstance(t,str) or not t.strip() or len(t)>2000 for t in inputs):
            raise ValueError("Invalid embedding batch")
        if model not in self.models():
            raise ProviderError("Embedding model must be installed locally")
        conn=self._connection()
        try:
            payload=json.dumps({"model":model,"input":inputs,"truncate":True}).encode()
            conn.request("POST","/api/embed",body=payload,headers={"Content-Type":"application/json"})
            response=conn.getresponse()
            self._check(response)
            raw=response.read(4*1024*1024+1)
            if len(raw)>4*1024*1024:
                raise ProviderError("Embedding response exceeded size limit")
            return vectors(json.loads(raw),len(inputs))
        except (ValueError,OSError,http.client.HTTPException) as exc:
            raise ProviderError("Local embedding unavailable or invalid") from exc
        finally:
            conn.close()

def rank_texts(provider,model,query,texts,limit=10):
    if not isinstance(query,str) or not 1<=len(query.strip())<=1000 or not 0<=len(texts)<=60 or not 1<=limit<=20:
        raise ValueError("Invalid semantic search input")
    if not texts:
        return []
    query_vector=provider.embed(model,[query.strip()])[0]
    scores=[]
    for offset in range(0,len(texts),16):
        batch=[text[:2000] for text in texts[offset:offset+16]]
        results=provider.embed(model,batch)
        for i,vector in enumerate(results,offset):
            if len(vector)!=len(query_vector):
                raise ValueError("Embedding model returned inconsistent dimensions")
            scores.append((i,sum(a*b for a,b in zip(vector,query_vector))))
    return sorted(scores,key=lambda row:row[1],reverse=True)[:limit]
