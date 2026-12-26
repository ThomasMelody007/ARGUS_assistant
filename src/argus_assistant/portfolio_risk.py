"""Descriptive concentration and user-defined deterministic scenarios."""
from collections import defaultdict
from decimal import Decimal
from .finance import money

KINDS=("Stock","ETF","Fund","Crypto")


def analyse(holdings, shocks=None):
    shocks={} if shocks is None else shocks
    if set(shocks)-set(KINDS):
        raise ValueError("Unknown asset kind")
    rates={kind:money(shocks.get(kind,0)) for kind in KINDS}
    if any(not -100<=rate<=100 for rate in rates.values()):
        raise ValueError("Scenario change must be between -100% and +100%")
    groups=defaultdict(lambda:{"known":Decimal(0),"change":Decimal(0),"unpriced":0,
                               "symbols":defaultdict(Decimal),"kinds":defaultdict(Decimal)})
    for row in holdings:
        group=groups[row["currency"]]
        if row["value"] is None:
            group["unpriced"]+=1
            continue
        value=row["value"]
        if row["kind"] not in rates or value<0 or not value.is_finite():
            raise ValueError("Invalid recorded holding")
        key=(row["symbol"].strip().upper(),row["kind"])
        group["known"]+=value
        group["symbols"][key]+=value
        group["kinds"][row["kind"]]+=value
        group["change"]+=value*rates[row["kind"]]/100
    result=[]
    for currency,group in sorted(groups.items()):
        known=group["known"]
        weights={key:value/known for key,value in group["symbols"].items()} if known else {}
        kind_weights={key:value/known for key,value in group["kinds"].items()} if known else {}
        result.append({"currency":currency,"known":known,"unpriced":group["unpriced"],
                       "weights":weights,"kind_weights":kind_weights,
                       "largest":max(weights.values()) if weights else None,
                       "hhi":sum((w*w for w in weights.values()),Decimal(0)) if weights else None,
                       "change":group["change"],"scenario":known+group["change"]})
    return result
