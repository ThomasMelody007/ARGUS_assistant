"""User-confirmed local bills; recording payment never initiates or proves one."""
from calendar import monthrange
from datetime import date,timedelta
from decimal import Decimal
import json
from .finance import money,CURRENCIES

CATEGORY="confirmed-bill"
CADENCES=("Once","Weekly","Monthly","Yearly")
KINDS=("Bill","Subscription","Direct debit","Standing order")

def _fields(name,currency,amount,due,cadence,kind,anchor=None):
    name=name.strip()
    day=date.fromisoformat(due)
    amount=money(amount)
    if not name or len(name)>120 or currency not in CURRENCIES or amount<=0 or cadence not in CADENCES or kind not in KINDS:
        raise ValueError("Invalid commitment fields")
    return name,{"currency":currency,"amount":str(amount),"due":day.isoformat(),"cadence":cadence,"kind":kind,
                 "anchor_day":day.day if anchor is None else anchor,"active":True,"last_marked_due":None}

def _advance(due,cadence,anchor):
    day=date.fromisoformat(due)
    if cadence=="Weekly":return (day+timedelta(days=7)).isoformat()
    if cadence=="Monthly":
        year,month=(day.year+1,1) if day.month==12 else (day.year,day.month+1)
    elif cadence=="Yearly":
        year,month=day.year+1,day.month
    else:raise ValueError("Not a repeating commitment")
    return date(year,month,min(anchor,monthrange(year,month)[1])).isoformat()

class BillBook:
    def __init__(self,ledger):
        self.store=ledger.store

    def list(self):
        rows=[{"id":row["id"],"name":row["title"],**json.loads(row["content"])} for row in self.store.list() if row["category"]==CATEGORY]
        return sorted(rows,key=lambda r:(not r["active"],r["due"],r["name"].casefold()))

    def add(self,name,currency,amount,due,cadence,kind,approved=False):
        if approved is not True:raise PermissionError("Approve saving a local commitment")
        title,fields=_fields(name,currency,amount,due,cadence,kind)
        item=self.store._item(title,json.dumps(fields),CATEGORY)
        with self.store.session() as (db,cipher):
            count=sum(self.store._decode(cipher,row[0])["category"]==CATEGORY for row in db.execute("SELECT ciphertext FROM memories"))
            if count>=500:raise ValueError("Commitment register is full")
            db.execute("INSERT INTO memories VALUES (?,?)",(item["id"],self.store._encode(cipher,item)))
        return item["id"]

    def mark_paid(self,ident,expected_due,approved=False):
        if approved is not True:raise PermissionError("Approve recording manual payment")
        with self.store.session() as (db,cipher):
            row=db.execute("SELECT ciphertext FROM memories WHERE id=?",(ident,)).fetchone()
            if row is None:raise ValueError("Commitment unavailable")
            item=self.store._decode(cipher,row[0])
            if item["category"]!=CATEGORY:raise ValueError("Not a commitment")
            data=json.loads(item["content"])
            if not data["active"] or data["due"]!=expected_due:raise ValueError("Refresh changed commitment")
            data["last_marked_due"]=expected_due
            if data["cadence"]=="Once":data["active"]=False
            else:data["due"]=_advance(data["due"],data["cadence"],data["anchor_day"])
            updated=self.store._item(item["title"],json.dumps(data),CATEGORY,ident)
            db.execute("UPDATE memories SET ciphertext=? WHERE id=?",(self.store._encode(cipher,updated),ident))

    def remove(self,ident,approved=False):
        if approved is not True:raise PermissionError("Approve removing a commitment")
        with self.store.session() as (db,cipher):
            row=db.execute("SELECT ciphertext FROM memories WHERE id=?",(ident,)).fetchone()
            if row is None or self.store._decode(cipher,row[0])["category"]!=CATEGORY:raise ValueError("Commitment unavailable")
            db.execute("DELETE FROM memories WHERE id=?",(ident,))

    def upcoming(self,today=None,days=7):
        today=today or date.today()
        if type(days) is not int or not 0<=days<=31:raise ValueError("Invalid time window")
        end=(today+timedelta(days=days)).isoformat()
        return [row for row in self.list() if row["active"] and row["due"]<=end]

def due_summary(row,today):
    state="Overdue" if row["due"]<today.isoformat() else "Due"
    return f"{state} {row['due']} · {row['name']} · {row['kind']} · {row['currency']} {Decimal(row['amount']):,.2f}"
