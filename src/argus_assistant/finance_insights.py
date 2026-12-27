"""Explainable, local review of recorded spending; not a fraud detector."""
from collections import defaultdict, deque
import hashlib
from datetime import date, timedelta
from decimal import Decimal
from itertools import groupby
from statistics import median
from .finance import money


def unusual_spending(transactions, accounts, as_of=None):
    as_of = as_of or date.today()
    accounts = {row["id"]: row for row in accounts}
    groups = defaultdict(list)
    seen = set()
    for row in transactions:
        account = row["account"]
        day = date.fromisoformat(row["date"])
        amount = money(row["amount"])
        if account not in accounts or amount >= 0 or not as_of - timedelta(days=210) <= day <= as_of:
            continue
        fingerprint = (account, row["fingerprint"])
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        merchant = " ".join(row["name"].casefold().split())
        if merchant:
            groups[(account, merchant)].append((day, -amount, row["name"],hashlib.sha256((account+"|"+row["fingerprint"]).encode()).hexdigest()))
    results = []
    for (account, _), rows in groups.items():
        history = deque(maxlen=12)
        for day, same_day in groupby(sorted(rows), key=lambda item: item[0]):
            current = list(same_day)
            while history and history[0][0] < day - timedelta(days=180):
                history.popleft()
            if day >= as_of - timedelta(days=30) and len(history) >= 3:
                typical = median([value for _, value in history])
                for _, amount, name, alert_key in current:
                    if amount >= 3 * typical and amount - typical >= Decimal("20"):
                        results.append({"date": day.isoformat(), "description": name, "alert_key":alert_key,
                            "account": accounts[account]["name"], "currency": accounts[account]["currency"],
                            "amount": amount, "typical": typical, "days": len(history)})
            # One median observation per date avoids treating duplicate/same-day rows as independent history.
            history.append((day, median([value for _, value, _, _ in current])))
    return sorted(results, key=lambda row: (row["date"], row["description"]), reverse=True)


def cash_flow_projection(transactions, accounts, as_of=None):
    """Thirty-day scenario based on three complete calendar months of records."""
    as_of = as_of or date.today()
    end = as_of.replace(day=1)
    start = end
    months = set()
    for _ in range(3):
        start = (start - timedelta(days=1)).replace(day=1)
        months.add(start.strftime("%Y-%m"))
    balances = {row["id"]: money(row["opening"]) for row in accounts}
    history = defaultdict(lambda: {"months": set(), "income": Decimal(0), "spending": Decimal(0)})
    future = defaultdict(int)
    for row in transactions:
        ident = row["account"]
        if ident not in balances:
            continue
        day = date.fromisoformat(row["date"])
        amount = money(row["amount"])
        if day > as_of:
            future[ident] += 1
            continue
        balances[ident] += amount
        if start <= day < end:
            record = history[ident]
            record["months"].add(day.strftime("%Y-%m"))
            if amount >= 0:
                record["income"] += amount
            else:
                record["spending"] -= amount
    factor = Decimal(30) / (end-start).days
    results = []
    for account in accounts:
        ident = account["id"]
        record = history[ident]
        result = {"account": account["name"], "currency": account["currency"],
                  "balance": balances[ident], "months": len(record["months"]),
                  "future_entries": future[ident], "income": None, "spending": None, "projected": None}
        if record["months"] == months:
            result["income"] = (record["income"]*factor).quantize(Decimal("0.01"))
            result["spending"] = (record["spending"]*factor).quantize(Decimal("0.01"))
            result["projected"] = result["balance"] + result["income"] - result["spending"]
        results.append(result)
    return results


class SpendingAlertTracker:
    """Session-only deduplication; no merchant or amount is retained."""
    def __init__(self):
        self.seen=set()

    def check(self,rows):
        keys={row["alert_key"] for row in rows}
        new=keys-self.seen
        self.seen.update(keys)
        return len(new)
