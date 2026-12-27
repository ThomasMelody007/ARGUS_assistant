"""Single-instrument historical paper replay. No broker, no real trades."""
from dataclasses import dataclass
from datetime import datetime,timezone
from decimal import Decimal,ROUND_HALF_UP
from .finance import money
from .investments import number
from .research_alignment import load_prices
from .file_management import _regular_path

CENT=Decimal("0.01")

def cash_round(value):return value.quantize(CENT,rounding=ROUND_HALF_UP)

@dataclass(frozen=True)
class Fill:
    decided_at:str
    observed_at:str
    side:str
    quantity:Decimal
    price:Decimal
    fee:Decimal
    status:str

class PaperReplay:
    def __init__(self,prices,initial_cash,fee_bps=0,currency="GBP"):
        if not 2<=len(prices)<=10000 or currency not in ("GBP","USD","EUR"):
            raise ValueError("Provide 2–10,000 price observations and supported currency")
        self._prices=[]
        for at,price in prices:
            if not isinstance(at,datetime) or at.utcoffset() is None or (self._prices and at<=self._prices[-1][0]):
                raise ValueError("Require chronological timezone-aware observations")
            value=number(price)
            if value<=0:raise ValueError("Price must be positive")
            self._prices.append((at.astimezone(timezone.utc),value))
        self.initial=money(initial_cash)
        if self.initial<=0 or type(fee_bps) is not int or not 0<=fee_bps<=1000:
            raise ValueError("Use positive fictional cash and 0–1000 basis point fee")
        self.currency=currency
        self.fee_bps=Decimal(fee_bps)/10000
        self.cash=self.initial
        self.units=Decimal(0)
        self.index=0
        self.pending=None
        self.fills=[]

    @classmethod
    def from_file(cls,path,initial_cash,fee_bps=0,currency="GBP"):
        return cls(load_prices(_regular_path(path)),initial_cash,fee_bps,currency)

    @property
    def current(self):return self._prices[self.index]

    @property
    def finished(self):return self.index==len(self._prices)-1

    @property
    def progress(self):return self.index+1,len(self._prices)

    def queue(self,side,quantity):
        if self.finished or self.pending is not None or side not in ("Buy","Sell"):
            raise ValueError("Replay finished or an order is already pending")
        amount=number(quantity)
        if amount<=0 or (side=="Sell" and amount>self.units):raise ValueError("Positive quantity required; no short selling")
        self.pending=(side,amount,self.current[0])

    def cancel(self):self.pending=None

    def advance(self):
        if self.finished:raise ValueError("End of supplied data")
        self.index+=1
        if self.pending is None:return None
        side,quantity,decided=self.pending
        self.pending=None
        observed,price=self.current
        gross=cash_round(quantity*price)
        fee=cash_round(gross*self.fee_bps)
        status="filled"
        if gross<=0:
            status="rejected: zero rounded value"
        elif side=="Buy":
            if gross+fee>self.cash:status="rejected: insufficient fictional cash"
            else:
                self.cash-=gross+fee
                self.units+=quantity
        else:
            if quantity>self.units or gross<fee:status="rejected: insufficient fictional units"
            else:
                self.cash+=gross-fee
                self.units-=quantity
        fill=Fill(decided.isoformat(),observed.isoformat(),side,quantity,price,fee if status=="filled" else Decimal(0),status)
        self.fills.append(fill)
        return fill

    def valuation(self):
        at,price=self.current
        nav=cash_round(self.cash+self.units*price)
        # Frictionless fractional buy-and-hold comparison, not an executable strategy.
        benchmark=cash_round(self.initial*price/self._prices[0][1])
        return {"time":at.isoformat(),"price":price,"cash":self.cash,"units":self.units,
                "value":nav,"pnl":nav-self.initial,"benchmark":benchmark}
