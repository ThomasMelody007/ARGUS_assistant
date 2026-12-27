"""Minimal opt-in local financial aggregates; no credentials or transaction details in prompts."""
from collections import defaultdict
from datetime import date
from decimal import Decimal
import json
from .finance import money,CURRENCIES
from .portfolio_allocation import allocation_by_kind


def finance_context(ledger,approved=False,as_of=None):
    if approved is not True:raise PermissionError("Explicit local summary approval required.")
    as_of=as_of or date.today()
    if type(as_of) is not date:raise ValueError("Invalid summary date.")
    records=ledger.store.list()
    accounts={}
    totals=defaultdict(lambda:{"recorded_balance":Decimal(0),"month_inflows":Decimal(0),
                               "month_outflows":Decimal(0),"accounts":0,"future_rows_excluded":0})
    for record in records:
        if record["category"]!="account":continue
        row=json.loads(record["content"])
        currency=row["currency"]
        if currency not in CURRENCIES:raise ValueError("Invalid recorded currency.")
        accounts[record["id"]]=currency
        totals[currency]["recorded_balance"]+=money(row["opening"])
        totals[currency]["accounts"]+=1
    for record in records:
        if record["category"]!="transaction":continue
        row=json.loads(record["content"])
        if row["account"] not in accounts:continue
        bucket=totals[accounts[row["account"]]]
        day=date.fromisoformat(row["date"])
        if day>as_of:
            bucket["future_rows_excluded"]+=1
            continue
        amount=money(row["amount"])
        bucket["recorded_balance"]+=amount
        if (day.year,day.month)==(as_of.year,as_of.month):
            bucket["month_inflows" if amount>=0 else "month_outflows"]+=abs(amount)
    data={"as_of":as_of.isoformat(),"source":"User-entered/imported records; no live bank data",
          "limitations":"Gross inflows/outflows may include transfers. No FX conversion or account names.",
          "currencies":[{"currency":currency,**{key:str(value) if isinstance(value,Decimal) else value for key,value in values.items()}}
                        for currency,values in sorted(totals.items())]}
    return _prompt(data)


def investment_context(portfolio,approved=False):
    if approved is not True:raise PermissionError("Explicit local summary approval required.")
    holdings=portfolio.holdings()
    groups=allocation_by_kind(holdings)
    data={"source":"Recorded holdings and prices; may be stale; no live brokerage data",
          "limitations":"No symbols, quantities, account IDs, exchange-rate conversion or investment returns. Unpriced holdings excluded.",
          "currencies":[{"currency":g["currency"],"priced_value":str(g["total"]),"unpriced_count":g["unpriced"],
                         "asset_allocation":[{"asset_type":r["kind"],"recorded_value":str(r["value"])} for r in g["rows"]]}
                        for g in groups]}
    return _prompt(data)


def _prompt(data):
    return ("Use the following explicitly approved local recorded financial summary as reference only. "
            "Explain recorded totals and limitations; do not infer missing records or recommend specific trades. "
            "No transfers, purchases, trades or account actions are authorized. "
            "Distinguish user-entered records from actual bank or market information.\n"
            "--- summary ---\n"+json.dumps(data,indent=2)+"\n--- end summary ---\n\nQuestion: ")
