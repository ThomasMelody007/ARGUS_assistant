"""Recorded balance and priced holding totals, isolated by currency."""
from datetime import date, datetime, timezone
from decimal import Decimal
from collections import defaultdict
import json
from .finance import money


def recorded_net_worth(ledger, portfolio, as_of=None):
    as_of = as_of or date.today()
    totals = defaultdict(lambda: {"cash": Decimal(0), "debt": Decimal(0),
                                  "holdings": Decimal(0), "unpriced": 0, "future": 0})
    accounts = {row["id"]: row for row in ledger.accounts()}
    balances = {ident: money(row["opening"]) for ident,row in accounts.items()}
    for row in ledger.transactions():
        ident = row["account"]
        if ident not in accounts:
            continue
        if date.fromisoformat(row["date"]) > as_of:
            totals[accounts[ident]["currency"]]["future"] += 1
        else:
            balances[ident] += money(row["amount"])
    for ident, balance in balances.items():
        totals[accounts[ident]["currency"]]["cash" if balance >= 0 else "debt"] += abs(balance)
    for row in portfolio.holdings():
        total = totals[row["currency"]]
        if row["value"] is None:
            total["unpriced"] += 1
        else:
            total["holdings"] += row["value"]
    return [{"currency": currency, **row, "known_net": row["cash"] - row["debt"] + row["holdings"]}
            for currency,row in sorted(totals.items())]


def save_snapshot(ledger, portfolio):
    rows=recorded_net_worth(ledger,portfolio)
    if not rows:
        raise ValueError("No recorded accounts or holdings")
    at=datetime.now(timezone.utc).isoformat()
    data={"at":at,"rows":[{k:str(v) if isinstance(v,Decimal) else v for k,v in row.items()} for row in rows]}
    return ledger.store.save(at,json.dumps(data),"net-worth-snapshot")


def snapshots(ledger):
    return sorted(ledger._rows("net-worth-snapshot"),key=lambda row:row["at"],reverse=True)
