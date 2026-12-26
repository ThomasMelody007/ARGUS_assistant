"""Read-only personal-finance calculations for manually entered/imported records."""
from datetime import date
from decimal import Decimal, InvalidOperation
import csv
import hashlib
import json
from pathlib import Path
from .memory import MemoryStore

CURRENCIES = {"GBP", "USD", "EUR"}

def money(value):
    try:
        result = Decimal(str(value))
        if not result.is_finite() or abs(result) > Decimal("100000000000") or result != result.quantize(Decimal("0.01")):
            raise ValueError("Enter a finite monetary amount with up to two decimal places")
        return result.quantize(Decimal("0.01"))
    except InvalidOperation as exc:
        raise ValueError("Invalid monetary amount") from exc

class Ledger:
    def __init__(self, path, credentials):
        self.store = MemoryStore(path, credentials, key_name="finance-encryption-key")

    def _rows(self, kind):
        return [{"id": row["id"], "name": row["title"], **json.loads(row["content"])}
                for row in self.store.list() if row["category"] == kind]

    def accounts(self):
        return self._rows("account")

    def add_account(self, name, currency="GBP", opening="0"):
        if currency not in CURRENCIES:
            raise ValueError("Supported account currencies: GBP, USD, EUR")
        return self.store.save(name, json.dumps({"currency":currency,"opening":str(money(opening))}), "account")

    def transactions(self, account_id=None):
        return sorted([row for row in self._rows("transaction") if account_id is None or row["account"] == account_id],
                      key=lambda row: row["date"], reverse=True)

    def _validated(self, account_id, day, description, amount, category="", external_id=""):
        if not description.strip():
            raise ValueError("Transaction description required")
        parsed = date.fromisoformat(day).isoformat()
        amount = str(money(amount))
        category = category.strip() or "Uncategorised"
        identity = [account_id, external_id] if external_id else [account_id, parsed, description.strip().casefold(), amount]
        fp = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
        return description.strip(), {"account":account_id,"date":parsed,"amount":amount,"category":category,"fingerprint":fp}

    def add_transaction(self, account_id, day, description, amount, category="", external_id=""):
        if account_id not in {a["id"] for a in self.accounts()}:
            raise ValueError("Account does not exist")
        title, record = self._validated(account_id, day, description, amount, category, external_id)
        return self.store.save(title, json.dumps(record), "transaction")

    def import_csv(self, account_id, path):
        if account_id not in {a["id"] for a in self.accounts()}:
            raise ValueError("Account does not exist")
        path = Path(path)
        if path.stat().st_size > 5*1024*1024:
            raise ValueError("CSV exceeds 5 MiB")
        prepared = []
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if not {"date","description","amount"}.issubset(reader.fieldnames or []):
                raise ValueError("CSV requires date, description and amount columns")
            for i, row in enumerate(reader):
                if i >= 5000:
                    raise ValueError("CSV exceeds 5,000 rows")
                prepared.append(self._validated(account_id, row["date"], row["description"], row["amount"],
                                                row.get("category") or "", row.get("id") or ""))
        seen = {t["fingerprint"] for t in self.transactions(account_id)}
        added = skipped = 0
        for title, record in prepared:
            if record["fingerprint"] in seen:
                skipped += 1
                continue
            self.store.save(title, json.dumps(record), "transaction")
            seen.add(record["fingerprint"])
            added += 1
        return added, skipped

    def balances(self):
        entries = self.transactions()
        return [{**account, "balance": money(account["opening"]) + sum((money(t["amount"]) for t in entries if t["account"] == account["id"]), Decimal("0"))}
                for account in self.accounts()]

    def month(self, month):
        # Aggregate by currency. Never add balances at unlike exchange rates.
        date.fromisoformat(month + "-01")
        accounts = {a["id"]:a["currency"] for a in self.accounts()}
        result = {}
        for t in self.transactions():
            if not t["date"].startswith(month + "-") or t["account"] not in accounts:
                continue
            currency = accounts[t["account"]]
            totals = result.setdefault(currency, {"income":Decimal("0"),"spending":Decimal("0")})
            amount = money(t["amount"])
            if amount >= 0:
                totals["income"] += amount
            else:
                totals["spending"] -= amount
        return result
