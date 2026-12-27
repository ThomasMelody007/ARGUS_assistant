"""Chronological research benchmark, not a trading or recommendation engine."""
from dataclasses import dataclass
from datetime import datetime
import csv
import hashlib
import io
import math
from pathlib import Path

@dataclass(frozen=True)
class Point:
    timestamp: datetime
    feature: float
    price: float

def _read_payload(path):
    with Path(path).open("rb") as stream:
        payload=stream.read(5*1024*1024+1)
    if len(payload)>5*1024*1024:
        raise ValueError("Series exceeds 5 MiB")
    return payload

def _parse_series(payload):
    points=[]
    with io.StringIO(payload.decode("utf-8-sig"),newline="") as file:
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

def load_series(path):
    return _parse_series(_read_payload(path))

def evaluate_file(path):
    """Hash exactly the bounded bytes that were actually evaluated."""
    payload=_read_payload(path)
    points=_parse_series(payload)
    report=evaluate(points)
    from datetime import timezone
    report["dataset_sha256"]=hashlib.sha256(payload).hexdigest()
    report["input_count"]=len(points)
    report["input_start"]=points[0].timestamp.astimezone(timezone.utc).isoformat()
    report["input_end"]=points[-1].timestamp.astimezone(timezone.utc).isoformat()
    report["method"]="chronological-linear-return-v1"
    steps={(b.timestamp-a.timestamp).total_seconds() for a,b in zip(points,points[1:])}
    step=next(iter(steps)) if len(steps)==1 else None
    report["cadence_seconds"]=int(step) if step is not None and step.is_integer() and 1<=step<=31*86400 else None
    return report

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
    calibration_start=int(len(rows)*.5)
    test=rows[split:]
    calibration=[row for row in rows[calibration_start:split] if row[3]<test[0][2]]
    train=[row for row in rows[:calibration_start] if row[3]<calibration[0][2]]
    if len(train)<10 or len(calibration)<4 or len(test)<5:
        raise ValueError("Insufficient training, calibration or holdout rows")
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
    # Calibrate an empirical error band using observations after fitting but before holdout.
    errors=sorted(abs(intercept+slope*x-y) for x,y,_,_ in calibration)
    if not all(math.isfinite(e) for e in errors):
        raise ValueError("Non-finite calibration error")
    rank=math.ceil(.8*(len(errors)+1))
    radius=errors[rank-1]
    bounds=[(p-radius,p+radius) for p in pred]
    if not all(math.isfinite(low) and math.isfinite(high) for low,high in bounds):
        raise ValueError("Non-finite error band")

    def correlation(sample):
        xs=[r[0] for r in sample]
        ys=[r[1] for r in sample]
        mx,my=sum(xs)/len(xs),sum(ys)/len(ys)
        sx=math.sqrt(sum((x-mx)**2 for x in xs))
        sy=math.sqrt(sum((y-my)**2 for y in ys))
        if not sx or not sy or not math.isfinite(sx*sy):
            return None
        value=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/(sx*sy)
        return max(-1.,min(1.,value)) if math.isfinite(value) else None

    results=[{"feature_at":r[2].isoformat(),"outcome_at":r[3].isoformat(),"prediction":p,
              "actual":r[1],"low":low,"high":high} for r,p,(low,high) in zip(test,pred,bounds)]
    coverage=sum(low<=value<=high for (low,high),value in zip(bounds,actual))/len(actual)
    return {"train_count":len(train),"calibration_count":len(calibration),"test_count":len(test),
            "calibration_last_outcome":calibration[-1][3].isoformat(),"slope":slope,"intercept":intercept,
            "train_correlation":correlation(train),"test_correlation":correlation(test),
            "error_radius":radius,"target_coverage":.8,"observed_coverage":coverage,
            "mae":mae(pred),"zero_return_mae":mae([0]*len(actual)),
            "mean_return_mae":mae([ym]*len(actual)),"results":results}


def explain_report(report):
    """Explain the actual historical fit; no invented causal explanation."""
    slope,intercept=report["slope"],report["intercept"]
    better=report["mae"]<report["zero_return_mae"]
    return "\n".join((
        "Historical linear model: estimated next-observation fractional return = intercept + slope × feature.",
        f"Intercept {intercept:.6g}; slope {slope:.6g} per supplied feature unit.",
        f"Fitted only on {report['train_count']} earlier observations; {report['calibration_count']} later observations calibrate the band; {report['test_count']} observations held out.",
        f"Holdout mean absolute error {report['mae']*100:.4f} percentage points; zero-return baseline {report['zero_return_mae']*100:.4f}.",
        "The model had lower error than the zero-return baseline on this holdout." if better else "The model did not beat the zero-return baseline on this holdout.",
        f"Empirical band ±{report['error_radius']*100:.4f} percentage points; observed coverage {report['observed_coverage']:.1%}.",
        "Feature units, source availability and causal meaning are user-supplied. This is historical evidence, not a real-time forecast or investment recommendation.",
    ))
