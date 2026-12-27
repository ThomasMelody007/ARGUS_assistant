from datetime import datetime, timezone, date
from decimal import Decimal, InvalidOperation
import json
from .memory import MemoryStore
from .finance import CURRENCIES

def number(value, decimals=8):
    try:
        d = Decimal(str(value))
        if not d.is_finite() or d < 0 or d > Decimal("100000000000") or d != d.quantize(Decimal(1).scaleb(-decimals)):
            raise ValueError("Invalid non-negative decimal value")
        return d
    except InvalidOperation as e:
        raise ValueError("Invalid decimal value") from e

class Portfolio:
    def __init__(self,path,credentials):
        self.store = MemoryStore(path,credentials,key_name="investments-encryption-key")

    def add(self,symbol,kind,currency,quantity,cost,price=None):
        if kind not in ("Stock","ETF","Fund","Crypto") or currency not in CURRENCIES:
            raise ValueError("Unsupported investment type or currency")
        quantity,cost = number(quantity),number(cost)
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        data = {"kind":kind,"currency":currency,"quantity":str(quantity),"cost":str(cost),"price":None,
                "price_at":None,"source":None}
        if price is not None and str(price).strip():
            data.update(price=str(number(price)),price_at=datetime.now(timezone.utc).isoformat(),source="Manual entry")
        return self.store.save(symbol.strip().upper(),json.dumps(data),"holding")

    def holdings(self):
        result = []
        for item in self.store.list():
            if item["category"]!="holding":
                continue
            data=json.loads(item["content"])
            quantity, cost = number(data["quantity"]), number(data["cost"])
            value = None if data["price"] is None else quantity*number(data["price"])
            result.append({"id":item["id"],"symbol":item["title"],**data,
                           "value":value,"cost_basis":quantity*cost,"pnl":None if value is None else value-quantity*cost})
        return result

    def set_sector(self,ident,sector,*,approved=False):
        from .portfolio_exposure import SECTORS
        if approved is not True:
            raise PermissionError("Approve the selected local classification")
        if sector is not None and sector not in SECTORS:
            raise ValueError("Unsupported sector")
        # Update the current encrypted record in one write transaction. Do not
        # copy a stale price or classify an ETF/fund as a direct company.
        with self.store.session() as (db,cipher):
            row=db.execute("SELECT ciphertext FROM memories WHERE id=?",(ident,)).fetchone()
            if row is None:raise ValueError("Holding no longer exists")
            item=self.store._decode(cipher,row[0])
            if item["category"]!="holding":raise ValueError("Select a direct stock holding")
            data=json.loads(item["content"])
            if data["kind"]!="Stock":raise ValueError("Only direct stock holdings can be classified")
            if sector is None:data.pop("sector",None)
            else:data["sector"]=sector
            updated=self.store._item(item["title"],json.dumps(data),"holding",ident)
            db.execute("UPDATE memories SET ciphertext=? WHERE id=?",(self.store._encode(cipher,updated),ident))
            self.store._invalidate_semantics(db)

    def update_price(self,ident,price):
        holding=next((h for h in self.holdings() if h["id"]==ident),None)
        if holding is None:
            raise ValueError("Holding does not exist")
        self._save_price(holding,price,datetime.now(timezone.utc).isoformat(),"Manual entry")

    def apply_quote(self,ident,quote):
        from .market_quotes import Quote,SOURCE
        holding=next((h for h in self.holdings() if h["id"]==ident),None)
        if not isinstance(quote,Quote) or holding is None or holding["kind"]!="Crypto" or (holding["symbol"],holding["currency"])!=(quote.symbol,quote.currency) or not quote.fresh():
            raise ValueError("Quote is stale, unavailable or does not match the selected cryptocurrency")
        if holding.get("source")==SOURCE and datetime.fromisoformat(holding["price_at"])>quote.market_at:
            raise ValueError("A newer quotation is already recorded")
        self._save_price(holding,quote.price,quote.market_at.isoformat(),SOURCE,quote.fetched_at.isoformat())

    def apply_equity_quote(self,ident,quote,approved=False):
        from .equity_quotes import EquityQuote,SOURCE
        if approved is not True:raise PermissionError("Approve the selected price update")
        holding=next((h for h in self.holdings() if h["id"]==ident),None)
        if not isinstance(quote,EquityQuote) or holding is None or holding["kind"] not in ("Stock","ETF") or (holding["symbol"],holding["currency"])!=(quote.symbol,quote.currency) or not quote.fresh():
            raise ValueError("Quote unavailable or does not match holding")
        if (holding["kind"]=="ETF")!=(quote.instrument=="ETF"):raise ValueError("Instrument type mismatch")
        if holding.get("price_date") and holding["price_date"]>quote.trading_day.isoformat():raise ValueError("Newer trading day already recorded")
        if holding.get("price_at") and datetime.fromisoformat(holding["price_at"]).date()>quote.trading_day:raise ValueError("Newer dated price already recorded")
        self._save_price(holding,quote.price,None,SOURCE,quote.fetched_at.isoformat(),quote.trading_day.isoformat())

    def _save_price(self,holding,price,price_at,source,retrieved_at=None,price_date=None):
        if holding is None:
            raise ValueError("Holding does not exist")
        data={key:holding[key] for key in ("kind","currency","quantity","cost")}
        if holding.get("sector") is not None:data["sector"]=holding["sector"]
        history=list(holding.get("price_history",[]))
        if holding["price"] is not None:
            history.append({"price":holding["price"],"at":holding.get("price_date") or holding["price_at"],"source":holding["source"]})
        data.update(price=str(number(price)),price_at=price_at,source=source,price_history=history[-100:])
        if price_date is not None:data["price_date"]=price_date
        if retrieved_at is not None:
            data["retrieved_at"]=retrieved_at
        self.store.save(holding["symbol"],json.dumps(data),"holding",holding["id"])

    def remove(self,ident):
        return self.store.delete(ident)

    def totals(self):
        result={}
        for item in self.holdings():
            totals=result.setdefault(item["currency"],{"known_value":Decimal(0),"known_pnl":Decimal(0),"unpriced":0})
            if item["value"] is None:
                totals["unpriced"]+=1
            else:
                totals["known_value"]+=item["value"]
                totals["known_pnl"]+=item["pnl"]
        return result

    def allocation(self):
        totals=self.totals()
        rows=[]
        for holding in self.holdings():
            total=totals[holding["currency"]]["known_value"]
            if holding["value"] is not None and total>0:
                rows.append({"symbol":holding["symbol"],"currency":holding["currency"],"value":holding["value"],"percent":holding["value"]/total*100})
        return rows

    def watch(self,symbol,kind,currency):
        if kind not in ("Stock","ETF","Fund","Crypto") or currency not in CURRENCIES:
            raise ValueError("Unsupported type or currency")
        return self.store.save(symbol.strip().upper(),json.dumps({"kind":kind,"currency":currency}),"watch")

    def watchlist(self):
        return [{"id":r["id"],"symbol":r["title"],**json.loads(r["content"])} for r in self.store.list() if r["category"]=="watch"]

    def record_dividend(self,symbol,currency,day,amount):
        if currency not in CURRENCIES or number(amount,2)<=0:
            raise ValueError("Invalid dividend amount or currency")
        day=date.fromisoformat(day).isoformat()
        return self.store.save(symbol.strip().upper(),json.dumps({"currency":currency,"date":day,"amount":str(number(amount,2))}),"dividend")

    def dividends(self):
        return sorted([{"id":r["id"],"symbol":r["title"],**json.loads(r["content"])} for r in self.store.list() if r["category"]=="dividend"],key=lambda r:r["date"],reverse=True)

def projection(initial,monthly,annual_rate,years):
    initial,monthly=number(initial,2),number(monthly,2)
    rate=Decimal(str(annual_rate))
    if not rate.is_finite() or not Decimal("-0.99")<=rate<=Decimal("1") or type(years) is not int or not 0<=years<=65:
        raise ValueError("Invalid scenario assumptions")
    monthly_rate=(1+rate)**(Decimal(1)/Decimal(12))-1
    for _ in range(years*12):
        initial=initial*(1+monthly_rate)+monthly
    return initial.quantize(Decimal("0.01"))
