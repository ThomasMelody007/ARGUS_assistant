"""Conservative, explainable recurring-outflow heuristics for recorded transactions."""
from calendar import monthrange
from collections import defaultdict
from datetime import date
from decimal import Decimal
from .finance import money

def potential_recurring(transactions,accounts):
    currencies={a["id"]:a["currency"] for a in accounts}
    groups=defaultdict(list)
    for t in transactions:
        amount=money(t["amount"])
        if amount>=0 or t["account"] not in currencies:
            continue
        name=" ".join(t["name"].casefold().split())
        if not name:
            continue
        groups[(t["account"],name)].append((date.fromisoformat(t["date"]),-amount,t["name"]))
    matches=[]
    for (account,_),rows in groups.items():
        rows.sort()
        recent=rows[-3:]
        if len(recent)<3:
            continue
        gaps=[(recent[i][0]-recent[i-1][0]).days for i in range(1,3)]
        if not all(25<=gap<=35 for gap in gaps):
            continue
        amounts=[r[1] for r in recent]
        if min(amounts)<=0 or max(amounts)-min(amounts)>max(Decimal("1"),min(amounts)*Decimal("0.1")):
            continue
        last=recent[-1][0]
        year,month=(last.year+1,1) if last.month==12 else (last.year,last.month+1)
        expected=date(year,month,min(last.day,monthrange(year,month)[1]))
        matches.append({"description":recent[-1][2],"currency":currencies[account],"amount":amounts[-1],
                        "last":last.isoformat(),"next_estimate":expected.isoformat(),"evidence":3})
    return sorted(matches,key=lambda r:r["next_estimate"])
