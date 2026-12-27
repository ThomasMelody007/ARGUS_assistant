"""Descriptive, trailing-window anomaly research; never a market signal or trade."""
from dataclasses import dataclass
from datetime import timezone
import math
from statistics import median

@dataclass(frozen=True)
class Anomaly:
    timestamp: str
    metric: str
    observed: float
    baseline: float
    robust_score: float

def detect(points,window=20,threshold=3.5):
    if type(window) is not int or not 5<=window<=120 or type(threshold) not in (int,float) or not math.isfinite(threshold) or not 2<=threshold<=10:
        raise ValueError("Invalid anomaly parameters")
    if not window+2<=len(points)<=20000:
        raise ValueError("Insufficient chronological rows")
    for p in points:
        if p.timestamp.tzinfo is None or p.timestamp.utcoffset() is None or not math.isfinite(p.feature) or not math.isfinite(p.price) or p.price<=0:
            raise ValueError("Invalid dated observation")
    if any(b.timestamp<=a.timestamp for a,b in zip(points,points[1:])):
        raise ValueError("Rows must be strictly chronological")
    returns=[None]+[b.price/a.price-1 for a,b in zip(points,points[1:])]
    if any(not math.isfinite(value) for value in returns[1:]):
        raise ValueError("Invalid historical return")
    events=[];tested=0;undefined=0
    for metric,values,start in (("Feature",[p.feature for p in points],window),("Realized return",returns,window+1)):
        for index in range(start,len(points)):
            # Exclude the observation itself and all future observations.
            history=values[index-window:index]
            center=median(history)
            mad=median(abs(value-center) for value in history)
            if not math.isfinite(mad) or mad<=0:
                undefined+=1
                continue
            score=.6744897501960817*(values[index]-center)/mad
            if not math.isfinite(score):
                undefined+=1
                continue
            tested+=1
            if abs(score)>=threshold:
                events.append(Anomaly(points[index].timestamp.astimezone(timezone.utc).isoformat(),metric,values[index],center,score))
    return sorted(events,key=lambda row:row.timestamp),tested,undefined
