"""User-classified direct stock exposure; no inferred industry or fund constituents."""
from collections import defaultdict
from decimal import Decimal
from .finance import CURRENCIES

SECTORS = ("Technology", "Financials", "Energy", "Materials", "Industrials",
           "Consumer discretionary", "Consumer staples", "Healthcare", "Utilities",
           "Real estate", "Communication services", "Other")
UNKNOWN = "Unclassified / no look-through"


def exposure(holdings, sector=None, shock=0):
    if sector is not None and sector not in SECTORS:
        raise ValueError("Select a supported sector")
    rate = Decimal(str(shock))
    if not rate.is_finite() or not -100 <= rate <= 100:
        raise ValueError("Shock must be between -100% and +100%")
    if sector is None and rate != 0:
        raise ValueError("Select a sector before applying a shock")
    groups = defaultdict(lambda: {"values": defaultdict(Decimal), "companies": defaultdict(Decimal),
                                  "unpriced": 0, "unpriced_selected": 0})
    for holding in holdings:
        currency, value = holding["currency"], holding["value"]
        if currency not in CURRENCIES:
            raise ValueError("Invalid recorded currency")
        group = groups[currency]
        tag = holding.get("sector") if holding["kind"] == "Stock" else None
        bucket = tag if tag in SECTORS else UNKNOWN
        if value is None:
            group["unpriced"] += 1
            if sector is not None and bucket == sector:
                group["unpriced_selected"] += 1
            continue
        if not isinstance(value, Decimal) or not value.is_finite() or value < 0:
            raise ValueError("Invalid recorded value")
        group["values"][bucket] += value
        if holding["kind"] == "Stock":
            group["companies"][(holding["symbol"], bucket)] += value
    results = []
    for currency, group in sorted(groups.items()):
        total = sum(group["values"].values(), Decimal(0))
        selected = group["values"].get(sector, Decimal(0))
        results.append({"currency": currency, "total": total, "unpriced": group["unpriced"],
                        "unpriced_selected": group["unpriced_selected"], "values": dict(group["values"]),
                        "companies": dict(group["companies"]), "selected_value": selected,
                        "hypothetical_change": selected * rate / 100})
    return results
