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


def subscription_candidates(transactions, accounts, as_of=None):
    """Find active-looking regular outflows, without assuming a subscription exists."""
    from datetime import timedelta
    from statistics import median

    as_of = as_of or date.today()
    known = {a["id"]: a for a in accounts}
    groups = defaultdict(list)
    for row in transactions:
        day = date.fromisoformat(row["date"])
        amount = money(row["amount"])
        name = " ".join(row["name"].casefold().split())
        if row["account"] in known and amount < 0 and name and day <= as_of:
            groups[(row["account"], name)].append((day, -amount, row["name"]))
    candidates = []
    for (account, _), rows in groups.items():
        rows.sort()
        # More recent evidence is preferred; repeated same-day payments are ambiguous.
        for cadence, count, low, high in (("Weekly", 4, 6, 8), ("Monthly", 3, 25, 35), ("Yearly", 3, 350, 380)):
            recent = rows[-count:]
            if len(recent) < count or not all(low <= (b[0]-a[0]).days <= high for a,b in zip(recent,recent[1:])):
                continue
            amounts = [r[1] for r in recent]
            if max(amounts)-min(amounts)>max(Decimal("0.50"),min(amounts)*Decimal("0.05")):
                continue
            last=recent[-1][0]
            if cadence=="Weekly":
                estimate=last+timedelta(days=7)
            elif cadence=="Monthly":
                year,month=(last.year+1,1) if last.month==12 else (last.year,last.month+1)
                anchor=max(r[0].day for r in recent)
                estimate=date(year,month,min(anchor,monthrange(year,month)[1]))
            else:
                estimate=date(last.year+1,last.month,min(last.day,monthrange(last.year+1,last.month)[1]))
            # Do not roll missed evidence forward: old candidates are visibly overdue.
            tolerance={"Weekly":7,"Monthly":35,"Yearly":60}[cadence]
            if (as_of-estimate).days>tolerance:
                continue
            candidates.append({"description":recent[-1][2],"account":account,
                               "account_name":known[account].get("name","Recorded account"),
                               "currency":known[account]["currency"],"amount":amounts[-1],
                               "typical":median(amounts),"cadence":cadence,
                               "last":last.isoformat(),"next_estimate":estimate.isoformat(),
                               "evidence":count,"overdue":estimate<as_of})
            break
    return sorted(candidates,key=lambda x:(x["next_estimate"],x["description"],x["account"]))
