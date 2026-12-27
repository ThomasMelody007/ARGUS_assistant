"""One-snapshot, currency-separated descriptive allocation for recorded holdings."""
from collections import defaultdict
from decimal import Decimal
from .finance import CURRENCIES
from .portfolio_risk import KINDS


def allocation_by_kind(holdings):
    groups = defaultdict(lambda: {"values": defaultdict(Decimal), "unpriced": 0})
    for holding in holdings:
        currency, kind, value = holding["currency"], holding["kind"], holding["value"]
        if currency not in CURRENCIES or kind not in KINDS:
            raise ValueError("Invalid recorded holding type or currency.")
        group = groups[currency]
        if value is None:
            group["unpriced"] += 1
        else:
            if not isinstance(value, Decimal) or not value.is_finite() or value < 0:
                raise ValueError("Invalid recorded holding value.")
            group["values"][kind] += value
    result = []
    for currency, group in sorted(groups.items()):
        total = sum(group["values"].values(), Decimal(0))
        rows = [{"kind": kind, "value": group["values"][kind],
                 "percent": group["values"][kind] / total * 100 if total else None}
                for kind in KINDS if kind in group["values"]]
        result.append({"currency": currency, "total": total, "unpriced": group["unpriced"], "rows": rows})
    return result
