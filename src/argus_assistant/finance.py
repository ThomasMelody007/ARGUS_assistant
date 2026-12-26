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

    def _category_history(self, account_id):
        """Only use previously recorded, explicitly named categories on this account."""
        history = {}
        for row in self.transactions(account_id):
            category = row["category"].strip()
            if row.get("auto_category") or not category or category.casefold() == "uncategorised":
                continue
            key = (" ".join(row["name"].casefold().split()), money(row["amount"]) < 0)
            choices = history.setdefault(key, {})
            label = category.casefold()
            if label not in choices or row["date"] < choices[label][0]:
                choices[label] = (row["date"], category)
        return history

    @staticmethod
    def _suggest(history, day, description, amount):
        key = (" ".join(description.casefold().split()), money(amount) < 0)
        eligible = [label for first_day, label in history.get(key, {}).values() if first_day < day]
        return eligible[0] if len(eligible) == 1 else None

    def suggest_category(self, account_id, day, description, amount):
        day = date.fromisoformat(day).isoformat()
        return self._suggest(self._category_history(account_id), day, description, amount)

    def add_transaction(self, account_id, day, description, amount, category="", external_id="", *, auto_category=False):
        if account_id not in {a["id"] for a in self.accounts()}:
            raise ValueError("Account does not exist")
        suggested = None
        if auto_category and not category.strip():
            suggested = self.suggest_category(account_id, day, description, amount)
            category = suggested or ""
        title, record = self._validated(account_id, day, description, amount, category, external_id)
        if suggested:
            record["auto_category"] = True
        return self.store.save(title, json.dumps(record), "transaction")

    def import_csv(self, account_id, path, *, auto_category=False):
        if account_id not in {a["id"] for a in self.accounts()}:
            raise ValueError("Account does not exist")
        path = Path(path)
        if path.stat().st_size > 5*1024*1024:
            raise ValueError("CSV exceeds 5 MiB")
        history = self._category_history(account_id) if auto_category else {}
        prepared = []
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if not {"date","description","amount"}.issubset(reader.fieldnames or []):
                raise ValueError("CSV requires date, description and amount columns")
            for i, row in enumerate(reader):
                if i >= 5000:
                    raise ValueError("CSV exceeds 5,000 rows")
                category = row.get("category") or ""
                suggested = None
                if auto_category and not category.strip():
                    day = date.fromisoformat(row["date"]).isoformat()
                    suggested = self._suggest(history, day, row["description"], row["amount"])
                    category = suggested or ""
                title, record = self._validated(account_id, row["date"], row["description"], row["amount"],
                                                category, row.get("id") or "")
                if suggested:
                    record["auto_category"] = True
                prepared.append((title, record))
        def fingerprint(row):
            if row["category"] != "transaction":
                return None
            record=json.loads(row["content"])
            return record["fingerprint"] if record["account"] == account_id else None
        return self.store.insert_batch(
            [(title,json.dumps(record),"transaction") for title,record in prepared],
            fingerprint)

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

    def set_budget(self,month,currency,category,limit):
        date.fromisoformat(month+"-01")
        if currency not in CURRENCIES or not category.strip() or len(category.strip())>80 or money(limit)<0:
            raise ValueError("Invalid budget details")
        category=category.strip()
        existing=next((r for r in self._rows("budget") if (r["month"],r["currency"],r["name"].casefold())==(month,currency,category.casefold())),None)
        return self.store.save(category,json.dumps({"month":month,"currency":currency,"limit":str(money(limit))}),"budget",existing["id"] if existing else None)

    def budget_status(self,month):
        date.fromisoformat(month+"-01")
        accounts={a["id"]:a["currency"] for a in self.accounts()}
        spending={}
        for t in self.transactions():
            amount=money(t["amount"])
            if t["date"].startswith(month+"-") and amount<0 and t["account"] in accounts:
                key=(accounts[t["account"]],t["category"].casefold())
                spending[key]=spending.get(key,Decimal("0"))-amount
        return [{**r,"spent":spending.get((r["currency"],r["name"].casefold()),Decimal("0")),
                 "remaining":money(r["limit"])-spending.get((r["currency"],r["name"].casefold()),Decimal("0"))}
                for r in self._rows("budget") if r["month"]==month]

    def add_goal(self,name,currency,target,saved="0"):
        if currency not in CURRENCIES or money(target)<=0 or money(saved)<0:
            raise ValueError("Invalid savings goal")
        return self.store.save(name,json.dumps({"currency":currency,"target":str(money(target)),"saved":str(money(saved))}),"goal")

    def update_goal(self,ident,saved):
        row=next((g for g in self._rows("goal") if g["id"]==ident),None)
        if row is None or money(saved)<0:
            raise ValueError("Invalid savings goal")
        return self.store.save(row["name"],json.dumps({"currency":row["currency"],"target":row["target"],"saved":str(money(saved))}),"goal",ident)

    def goals(self):
        return [{**r,"remaining":max(Decimal("0"),money(r["target"])-money(r["saved"]))} for r in self._rows("goal")]
