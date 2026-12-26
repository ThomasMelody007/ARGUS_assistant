"""Explainable, local review of recorded spending; not a fraud detector."""
from collections import defaultdict, deque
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
            groups[(account, merchant)].append((day, -amount, row["name"]))
    results = []
    for (account, _), rows in groups.items():
        history = deque(maxlen=12)
        for day, same_day in groupby(sorted(rows), key=lambda item: item[0]):
            current = list(same_day)
            while history and history[0][0] < day - timedelta(days=180):
                history.popleft()
            if day >= as_of - timedelta(days=30) and len(history) >= 3:
                typical = median([value for _, value in history])
                for _, amount, name in current:
                    if amount >= 3 * typical and amount - typical >= Decimal("20"):
                        results.append({"date": day.isoformat(), "description": name,
                            "account": accounts[account]["name"], "currency": accounts[account]["currency"],
                            "amount": amount, "typical": typical, "days": len(history)})
            # One median observation per date avoids treating duplicate/same-day rows as independent history.
            history.append((day, median([value for _, value, _ in current])))
    return sorted(results, key=lambda row: (row["date"], row["description"]), reverse=True)
