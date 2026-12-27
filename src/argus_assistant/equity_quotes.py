"""Authorized Alpha Vantage end-of-day quote preview, separate from live trades."""
from dataclasses import dataclass
from datetime import date,datetime,timezone
from decimal import Decimal
from urllib.parse import urlencode
import http.client,json,re
from .investments import number

HOST="www.alphavantage.co"
SOURCE="Alpha Vantage · end-of-day"
LIMIT=128*1024

@dataclass(frozen=True)
class EquityQuote:
    symbol:str
    currency:str
    price:Decimal
    trading_day:date
    fetched_at:datetime
    instrument:str

    def fresh(self,now=None):
        now=now or datetime.now(timezone.utc)
        return 0<=(now-self.fetched_at).total_seconds()<=900 and 0<=(now.date()-self.trading_day).days<=7

def equity_symbol(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,14}",value.strip().upper()):
        raise ValueError("Invalid equity symbol")
    return value.strip().upper()

def resolve_symbol(data,symbol):
    if not isinstance(data,dict) or not isinstance(data.get("bestMatches"),list) or len(data["bestMatches"])>100:
        raise ValueError("Symbol metadata unavailable")
    matches=[row for row in data["bestMatches"] if isinstance(row,dict) and row.get("1. symbol")==symbol]
    if len(matches)!=1:raise ValueError("Exact instrument identity unavailable")
    row=matches[0]
    currency=row.get("8. currency")
    kind=row.get("3. type")
    if currency!="USD" or row.get("4. region")!="United States" or kind not in ("Equity","ETF"):
        raise ValueError("Only USD-denominated US equities and ETFs supported")
    return currency,kind

def parse_equity(data,symbol,currency,kind,now=None):
    now=now or datetime.now(timezone.utc)
    symbol=equity_symbol(symbol)
    if currency!="USD" or kind not in ("Equity","ETF"):raise ValueError("Unsupported instrument")
    quote=data.get("Global Quote") if isinstance(data,dict) else None
    if not isinstance(quote,dict) or quote.get("01. symbol")!=symbol:raise ValueError("Exact quote unavailable")
    price=number(quote["05. price"])
    trading_day=date.fromisoformat(quote["07. latest trading day"])
    if price<=0 or trading_day>now.date():raise ValueError("Invalid equity quote")
    return EquityQuote(symbol,currency,price,trading_day,now,kind)

class EquityClient:
    def _get(self,params,key):
        connection=http.client.HTTPSConnection(HOST,timeout=15)
        try:
            connection.request("GET","/query?"+urlencode({**params,"apikey":key}),headers={"Accept":"application/json","User-Agent":"ARGUS-Assistant"})
            response=connection.getresponse()
            if response.status!=200:raise RuntimeError(f"Equity market data unavailable (HTTP {response.status})")
            raw=response.read(LIMIT+1)
            if len(raw)>LIMIT:raise ValueError("Equity response too large")
            return json.loads(raw)
        finally:connection.close()

    def fetch(self,symbol,key,approved=False):
        if approved is not True:raise PermissionError("Approve quote and instrument metadata requests")
        if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9]{8,128}",key):
            raise ValueError("Valid Alpha Vantage API key required")
        symbol=equity_symbol(symbol)
        currency,kind=resolve_symbol(self._get({"function":"SYMBOL_SEARCH","keywords":symbol},key),symbol)
        return parse_equity(self._get({"function":"GLOBAL_QUOTE","symbol":symbol},key),symbol,currency,kind)
