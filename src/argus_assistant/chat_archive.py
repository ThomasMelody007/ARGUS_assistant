"""Explicit encrypted local chat archives. No automatic retrieval or cloud sharing."""
import json
from .memory import MemoryStore

def validate_messages(messages):
    if not isinstance(messages,list) or not 1<=len(messages)<=200:
        raise ValueError("Conversation is empty or exceeds the archive limit")
    copied=[]
    for item in messages:
        if not isinstance(item,dict) or item.get("role") not in ("user","assistant") or not isinstance(item.get("content"),str):
            raise ValueError("Invalid archived message")
        copied.append({"role":item["role"],"content":item["content"]})
    raw=json.dumps(copied,ensure_ascii=False)
    if len(raw)>19000:
        raise ValueError("Conversation exceeds 19,000-character archive limit")
    return raw

class ChatArchive:
    def __init__(self,path,credentials):
        self.store=MemoryStore(path,credentials,key_name="chat-history-encryption-key")

    def save(self,title,messages):
        return self.store.save(title,validate_messages(messages),"chat")

    def list(self):
        return [{"id":row["id"],"title":row["title"],"updated":row["updated"]} for row in self.store.list() if row["category"]=="chat"]

    def load(self,ident):
        row=next((r for r in self.store.list() if r["id"]==ident and r["category"]=="chat"),None)
        if row is None:
            raise ValueError("Archived conversation unavailable")
        return json.loads(validate_messages(json.loads(row["content"])))

    def delete(self,ident):
        return self.store.delete(ident)
