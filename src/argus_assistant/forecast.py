"""Chronological research benchmark, not a trading or recommendation engine."""
from dataclasses import dataclass
from datetime import datetime
import csv
import math
from pathlib import Path

@dataclass(frozen=True)
class Point:
    timestamp: datetime
    feature: float
    price: float

def load_series(path):
    path=Path(path)
    if path.stat().st_size>5*1024*1024:
        raise ValueError("Series exceeds 5 MiB")
    points=[]
    with path.open(encoding="utf-8-sig",newline="") as file:
        reader=csv.DictReader(file)
        if not {"timestamp","feature","price"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV requires timestamp, feature, price")
        for row in reader:
            if len(points)>=20000:
                raise ValueError("Series exceeds 20,000 rows")
            at=datetime.fromisoformat(row["timestamp"].replace("Z","+00:00"))
            feature,price=float(row["feature"]),float(row["price"])
            if at.tzinfo is None or not math.isfinite(feature) or not math.isfinite(price) or price<=0:
                raise ValueError("Invalid dated feature or price")
            points.append(Point(at,feature,price))
    return points

def evaluate(points):
    """One-step returns; all coefficients fit on strictly earlier observations."""
    if len(points)<31:
        raise ValueError("At least 31 timestamped observations are required")
    for point in points:
        if point.timestamp.tzinfo is None or not math.isfinite(point.feature) or not math.isfinite(point.price) or point.price<=0:
            raise ValueError("Invalid historical observation")
    if any(b.timestamp<=a.timestamp for a,b in zip(points,points[1:])):
        raise ValueError("Rows must be strictly chronological with unique timestamps")
    rows=[(a.feature,b.price/a.price-1,a.timestamp,b.timestamp) for a,b in zip(points,points[1:])]
    if any(not math.isfinite(r[1]) for r in rows):
        raise ValueError("Non-finite return")
    split=int(len(rows)*.7)
    test=rows[split:]
    train=[row for row in rows[:split] if row[3]<test[0][2]]
    if len(train)<10 or len(test)<5:
        raise ValueError("Insufficient training or holdout rows")
    xm=sum(row[0] for row in train)/len(train)
    ym=sum(row[1] for row in train)/len(train)
    denominator=sum((row[0]-xm)**2 for row in train)
    if not math.isfinite(denominator) or denominator<=0:
        raise ValueError("Training feature has insufficient variation")
    slope=sum((row[0]-xm)*(row[1]-ym) for row in train)/denominator
    intercept=ym-slope*xm
    if not math.isfinite(slope) or not math.isfinite(intercept):
        raise ValueError("Regression fit is unstable")
    pred=[intercept+slope*x for x,_,_,_ in test]
    actual=[y for _,y,_,_ in test]
    if not all(math.isfinite(p) for p in pred):
        raise ValueError("Non-finite prediction")
    def mae(values):
        return sum(abs(p-a) for p,a in zip(values,actual))/len(actual)
    results=[{"feature_at":r[2].isoformat(),"outcome_at":r[3].isoformat(),"prediction":p,"actual":r[1]} for r,p in zip(test,pred)]
    return {"train_count":len(train),"test_count":len(test),"slope":slope,"intercept":intercept,
            "mae":mae(pred),"zero_return_mae":mae([0]*len(actual)),
            "mean_return_mae":mae([ym]*len(actual)),"results":results}
