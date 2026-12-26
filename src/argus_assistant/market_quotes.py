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
