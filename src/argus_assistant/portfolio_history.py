"""Explicit recorded portfolio valuation snapshots, not return or trading records."""
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
import json

CATEGORY="portfolio-valuation"


def capture_valuation(portfolio, approved=False, now=None):
    if approved is not True:
        raise PermissionError("Portfolio snapshot requires explicit approval.")
    at=now or datetime.now(timezone.utc)
    if at.tzinfo is None or at.utcoffset() is None:
        raise ValueError("Snapshot time must include a time zone.")
    groups=defaultdict(lambda: {"value":Decimal(0),"cost_basis_priced":Decimal(0),
                                "unpriced":0,"priced":0})
    for holding in portfolio.holdings():
        bucket=groups[holding["currency"]]
        if holding["value"] is None:
            bucket["unpriced"]+=1
        else:
            bucket["priced"]+=1
            bucket["value"]+=holding["value"]
            bucket["cost_basis_priced"]+=holding["cost_basis"]
    if not groups:
        raise ValueError("No recorded holdings to capture.")
    rows=[]
    for currency, group in sorted(groups.items()):
        rows.append({"currency":currency,"known_value":str(group["value"]),
                     "priced_cost_basis":str(group["cost_basis_priced"]),
                     "unrealised_pnl":str(group["value"]-group["cost_basis_priced"]),
                     "priced":group["priced"],"unpriced":group["unpriced"]})
    stamp=at.astimezone(timezone.utc).isoformat()
    payload={"captured_at":stamp,"rows":rows}
    return portfolio.store.save(stamp,json.dumps(payload),CATEGORY)


def valuation_history(portfolio):
    rows=[]
    for record in portfolio.store.list():
        if record["category"]==CATEGORY:
            rows.append({"id":record["id"],**json.loads(record["content"])})
    return sorted(rows,key=lambda r:r["captured_at"],reverse=True)


def delete_valuation(portfolio, ident, approved=False):
    if approved is not True:
        raise PermissionError("Deleting portfolio history requires explicit approval.")
    with portfolio.store.session() as (db,cipher):
        row=db.execute("SELECT ciphertext FROM memories WHERE id=?",(ident,)).fetchone()
        if row is None or portfolio.store._decode(cipher,row[0])["category"]!=CATEGORY:
            return False
        db.execute("DELETE FROM memories WHERE id=?",(ident,))
        portfolio.store._invalidate_semantics(db)
        return True


def series_for_currency(history,currency):
    """Recorded points only. No invented values for absent/unpriced-only currencies."""
    result=[]
    for record in history:
        at=datetime.fromisoformat(record["captured_at"])
        if at.tzinfo is None or at.utcoffset() is None:
            raise ValueError("Invalid snapshot timestamp.")
        for row in record["rows"]:
            if row["currency"]!=currency or row["priced"]<=0:
                continue
            value=Decimal(row["known_value"])
            if not value.is_finite() or value<0:
                raise ValueError("Invalid snapshot value.")
            result.append((at.astimezone(timezone.utc),value))
    return sorted(result,key=lambda pair:pair[0])
