"""Create a timestamp-aligned dataset from locally stored feed counts and supplied prices."""
import csv,io
from datetime import datetime,timedelta
from decimal import Decimal,InvalidOperation
from pathlib import Path


def _time(value):
    at=datetime.fromisoformat(value.replace("Z","+00:00"))
    if at.tzinfo is None:
        raise ValueError("All timestamps must include a timezone")
    return at


def load_prices(path):
    path=Path(path)
    with path.open("rb") as stream:
        payload=stream.read(5*1024*1024+1)
    if len(payload)>5*1024*1024:
        raise ValueError("Price CSV exceeds 5 MiB")
    result=[]
    with io.StringIO(payload.decode("utf-8-sig"),newline="") as file:
        reader=csv.DictReader(file)
        if not {"timestamp","price"}.issubset(reader.fieldnames or []):
            raise ValueError("Price CSV requires timestamp and price")
        for row in reader:
            if len(result)>=10000:
                raise ValueError("Price CSV exceeds 10,000 rows")
            try:
                at=_time(row["timestamp"])
                price=Decimal(row["price"])
                if not price.is_finite() or not 0<price<=Decimal("100000000000"):
                    raise ValueError("Invalid price")
            except (TypeError,InvalidOperation,AttributeError) as exc:
                raise ValueError("Invalid dated price") from exc
            if result and at<=result[-1][0]:
                raise ValueError("Price timestamps must be strictly chronological")
            result.append((at,price))
    return result


def align_prices(prices, observations, max_lag_minutes=60):
    if type(max_lag_minutes) is not int or not 1<=max_lag_minutes<=1440:
        raise ValueError("Maximum collection lag must be 1–1440 minutes")
    feeds={}
    selected=None
    for row in observations:
        identity=(row.metric,row.source)
        if selected is None:
            selected=identity
        elif selected!=identity:
            raise ValueError("Select one metric and source before aligning")
        if row.provider_at is None or "mismatch" in row.quality.casefold():
            continue
        at=_time(row.retrieved_at)
        provider=_time(row.provider_at)
        if provider>at or type(row.count) is not int or row.count<0:
            continue
        if at in feeds and feeds[at].count!=row.count:
            raise ValueError("Conflicting observations at the same collection timestamp")
        feeds[at]=row
    ordered=sorted(feeds.items())
    index=0
    latest=None
    matched=[]
    previous=None
    for at,price in prices:
        if previous is not None and at<=previous:
            raise ValueError("Price timestamps must be strictly chronological")
        previous=at
        while index<len(ordered) and ordered[index][0]<=at:
            latest=ordered[index]
            index+=1
        if latest is None or at-latest[0]>timedelta(minutes=max_lag_minutes):
            continue
        observation=latest[1]
        matched.append({"timestamp":at.isoformat(),"feature":observation.count,"price":str(price),
                        "collected_at":latest[0].isoformat(),"provider_at":observation.provider_at,
                        "metric":observation.metric,"source":observation.source})
    return matched


def export_aligned(path, rows):
    if not rows:
        raise ValueError("No aligned observations; nothing exported")
    with Path(path).open("x",encoding="utf-8",newline="") as file:
        writer=csv.DictWriter(file,fieldnames=["timestamp","feature","price","collected_at","provider_at","metric","source"])
        writer.writeheader()
        writer.writerows(rows)
