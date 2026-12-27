"""Read-only same-currency comparison with a user-entered statement closing balance."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
import json
from .finance import money,CURRENCIES


@dataclass(frozen=True)
class Reconciliation:
    currency: str
    as_of: date
    opening: Decimal
    recorded_net: Decimal
    recorded: Decimal
    statement: Decimal
    difference: Decimal
    included: int
    excluded_later: int


def compare_statement(ledger, account_id, as_of, currency, closing, *, approved=False, today=None):
    if approved is not True:
        raise PermissionError("Explicit local balance comparison approval required")
    today=today or date.today()
    if type(as_of) is not date or as_of>today or currency not in CURRENCIES:
        raise ValueError("Select a supported currency and historical closing date")
    statement=money(closing)
    # Read one decrypted record snapshot, not separate account/transaction reads.
    records=ledger.store.list()
    account=next((r for r in records if r['category']=='account' and r['id']==account_id),None)
    if account is None:
        raise ValueError("Selected account is unavailable")
    fields=json.loads(account['content'])
    if fields['currency']!=currency:
        raise ValueError("Statement and ledger currency must match exactly")
    opening=money(fields['opening'])
    net=Decimal('0.00')
    included=excluded=0
    for record in records:
        if record['category']!='transaction':continue
        row=json.loads(record['content'])
        if row['account']!=account_id:continue
        if date.fromisoformat(row['date'])>as_of:
            excluded+=1
            continue
        net+=money(row['amount'])
        included+=1
    recorded=opening+net
    return Reconciliation(currency,as_of,opening,net,recorded,statement,statement-recorded,included,excluded)
