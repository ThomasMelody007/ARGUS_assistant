"""Read-only public Coinbase Exchange last-trade snapshots; no account API."""
from dataclasses import dataclass
from datetime import datetime,timezone
from decimal import Decimal,InvalidOperation
import http.client
import json
import re

HOST="api.exchange.coinbase.com"
SOURCE="Coinbase Exchange"


@dataclass(frozen=True)
class Quote:
    symbol: str
    currency: str
    price: Decimal
    market_at: datetime
    fetched_at: datetime

    def fresh(self,now=None):
        now=now or datetime.now(timezone.utc)
        return (-30<=(now-self.market_at).total_seconds()<=300
                and 0<=(now-self.fetched_at).total_seconds()<=300)


def pair(symbol,currency):
    symbol=symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{2,10}",symbol) or currency not in {"GBP","USD","EUR"}:
        raise ValueError("Unsupported public quote pair")
    return symbol,currency


def parse_quote(data,symbol,currency,now=None):
    symbol,currency=pair(symbol,currency)
    now=now or datetime.now(timezone.utc)
    price=Decimal(data["price"])
    at=datetime.fromisoformat(data["time"].replace("Z","+00:00"))
    if not price.is_finite() or not 0<price<=Decimal("100000000000") or price!=price.quantize(Decimal("0.00000001")):
        raise ValueError("Invalid public price")
    if at.tzinfo is None:
        raise ValueError("Missing market timestamp timezone")
    return Quote(symbol,currency,price,at.astimezone(timezone.utc),now)


class MarketClient:
    def fetch(self,symbol,currency,*,approved=False):
        if approved is not True:
            raise PermissionError("Market quote requires approval")
        symbol,currency=pair(symbol,currency)
        conn=http.client.HTTPSConnection(HOST,timeout=15)
        try:
            conn.request("GET",f"/products/{symbol}-{currency}/ticker",headers={"Accept":"application/json","User-Agent":"ARGUS-Assistant"})
            response=conn.getresponse()
            if response.status!=200:
                raise RuntimeError("Public price pair unavailable")
            limit=65536
            payload=response.read(limit+1)
            if len(payload)>limit:
                raise RuntimeError("Public price response too large")
            return parse_quote(json.loads(payload),symbol,currency)
        except (ValueError,TypeError,KeyError,AttributeError,InvalidOperation,OSError,http.client.HTTPException) as exc:
            raise RuntimeError("Public price unavailable or invalid") from exc
        finally:
            conn.close()


def completed_hourly_prices(data,start,end):
    """Use completed candle end time, never the start as an observed closing price."""
    from datetime import timedelta
    if not isinstance(data,list) or len(data)>300:
        raise ValueError("Invalid bounded candle list")
    prices={}
    for row in data:
        if not isinstance(row,list) or len(row)!=6 or type(row[0]) is not int or row[0]%3600:
            raise ValueError("Invalid hourly candle")
        at=datetime.fromtimestamp(row[0],timezone.utc)
        if not start<=at<end:
            continue
        close=Decimal(str(row[4]))
        if not close.is_finite() or not 0<close<=Decimal("100000000000"):
            raise ValueError("Invalid closing price")
        if at in prices:
            raise ValueError("Duplicate hourly candle")
        prices[at]=close
    if not prices:
        raise ValueError("No completed candles returned")
    return [{"timestamp":(at+timedelta(hours=1)).isoformat(),"price":str(close),
             "period_start":at.isoformat()} for at,close in sorted(prices.items())]


def fetch_hourly_history(symbol,currency,*,approved=False,now=None):
    """One bounded seven-day public history request; no gaps are imputed."""
    from datetime import timedelta
    from urllib.parse import urlencode
    if approved is not True:
        raise PermissionError("Public historical prices require approval")
    symbol,currency=pair(symbol,currency)
    now=now or datetime.now(timezone.utc)
    end=now.astimezone(timezone.utc).replace(minute=0,second=0,microsecond=0)
    start=end-timedelta(days=7)
    query=urlencode({"start":start.isoformat(),"end":end.isoformat(),"granularity":3600})
    conn=http.client.HTTPSConnection(HOST,timeout=15)
    try:
        conn.request("GET",f"/products/{symbol}-{currency}/candles?{query}",headers={"Accept":"application/json","User-Agent":"ARGUS-Assistant"})
        response=conn.getresponse()
        if response.status!=200:
            raise RuntimeError("Public historical price pair unavailable")
        limit=262144
        payload=response.read(limit+1)
        if len(payload)>limit:
            raise RuntimeError("Historical response exceeded limit")
        rows=completed_hourly_prices(json.loads(payload,parse_float=Decimal),start,end)
        return [{**row,"source":SOURCE,"pair":f"{symbol}-{currency}"} for row in rows]
    except (ValueError,TypeError,OverflowError,InvalidOperation,OSError,http.client.HTTPException) as exc:
        raise RuntimeError("Historical prices unavailable or invalid") from exc
    finally:
        conn.close()


def export_hourly_prices(path,rows):
    import csv
    from pathlib import Path
    if not rows:
        raise ValueError("No completed candles available")
    with Path(path).open("x",encoding="utf-8",newline="") as file:
        writer=csv.DictWriter(file,fieldnames=["timestamp","price","period_start","source","pair"])
        writer.writeheader()
        writer.writerows(rows)
