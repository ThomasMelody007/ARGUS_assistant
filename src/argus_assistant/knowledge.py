"""Explicit keyword search across selected encrypted local knowledge sources."""
from dataclasses import dataclass
from .memory import MemoryStore
from .planner import Planner
from .briefing_history import BriefingHistory

SOURCES=('Memories','Personal notes','Saved research')

@dataclass(frozen=True)
class KnowledgeMatch:
    source:str
    title:str
    excerpt:str


def search_knowledge(query, selected, providers, limit=30):
    terms=query.casefold().split()
    if not terms or len(query)>300 or not selected or set(selected)-set(SOURCES) or type(limit) is not int or not 1<=limit<=100:
        raise ValueError('Choose knowledge sources and a query of 1–300 characters')
    hits=[]
    unavailable=[]
    for source in SOURCES:
        if source not in selected:continue
        try:
            for title,body in providers[source]():
                folded=(title+' '+body).casefold()
                if not all(t in folded for t in terms):continue
                score=sum(folded.count(t) for t in terms)
                positions=[body.casefold().find(t) for t in terms]
                positions=[p for p in positions if p>=0]
                first=max(0,min(positions)-200) if positions else 0
                excerpt=('… ' if first else '')+body[first:first+1200]+(' … [truncated]' if first+1200<len(body) else '')
                hits.append((score,KnowledgeMatch(source,title[:200],excerpt)))
        except Exception:
            unavailable.append(source)
    return [match for _,match in sorted(hits,key=lambda p:p[0],reverse=True)[:limit]],unavailable,len(hits)>limit


def local_search(root, vault, query, selected):
    providers={
        'Memories':lambda:((r['title'],r['content']) for r in MemoryStore(root/'memory.db',vault).list(query)),
        'Personal notes':lambda:((r['title'],r['notes']) for r in Planner(root/'planner.db',vault).list('note')),
        'Saved research':lambda:((r['title'],r['content']) for r in BriefingHistory(root/'research.db',vault,'research').list()),
    }
    return search_knowledge(query,selected,providers)
