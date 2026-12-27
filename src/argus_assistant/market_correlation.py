"""Descriptive aligned historical returns, not a forecast or trading signal."""
from dataclasses import dataclass
from datetime import timedelta,timezone
import math
from .research_alignment import load_prices

@dataclass(frozen=True)
class CorrelationResult:
    interval:str
    paired_count:int
    first_end:str|None
    last_end:str|None
    excluded_a:int
    excluded_b:int
    correlation:float|None

def _returns(rows,step):
    values={}
    for (a,pa),(b,pb) in zip(rows,rows[1:]):
        a=a.astimezone(timezone.utc);b=b.astimezone(timezone.utc)
        if b-a!=step:continue
        value=float(pb/pa-1)
        if not math.isfinite(value):raise ValueError("Non-finite return.")
        values[(a,b)]=value
    return values

def compare_returns(rows_a,rows_b,interval="hourly"):
    if interval not in ("hourly","daily"):raise ValueError("Choose hourly or 24-hour daily periods.")
    step=timedelta(hours=1) if interval=="hourly" else timedelta(days=1)
    for rows in (rows_a,rows_b):
        if len(rows)>10000:raise ValueError("Series exceeds 10,000 observations.")
        if any(t.utcoffset() is None or not math.isfinite(float(p)) or p<=0 for t,p in rows):
            raise ValueError("Invalid dated price.")
        if any(b[0]<=a[0] for a,b in zip(rows,rows[1:])):
            raise ValueError("Price timestamps must be unique and chronological.")
    a,b=_returns(rows_a,step),_returns(rows_b,step)
    shared=sorted(set(a)&set(b))
    value=None
    if len(shared)>=10:
        xs=[a[k] for k in shared];ys=[b[k] for k in shared]
        mx=math.fsum(xs)/len(xs);my=math.fsum(ys)/len(ys)
        sx=math.sqrt(math.fsum((x-mx)**2 for x in xs))
        sy=math.sqrt(math.fsum((y-my)**2 for y in ys))
        if sx and sy:
            value=math.fsum((x-mx)*(y-my) for x,y in zip(xs,ys))/(sx*sy)
            value=max(-1.,min(1.,value))
    return CorrelationResult(interval,len(shared),shared[0][1].isoformat() if shared else None,
                             shared[-1][1].isoformat() if shared else None,
                             max(0,len(rows_a)-1-len(shared)),max(0,len(rows_b)-1-len(shared)),value)

def compare_files(a,b,interval):
    return compare_returns(load_prices(a),load_prices(b),interval)

def format_correlation(result):
    value="undefined (fewer than 10 matching periods or constant returns)" if result.correlation is None else f"{result.correlation:.4f}"
    return "\n".join((
        f"Historical Pearson return correlation: {value}",
        f"Cadence: {result.interval} (exact UTC period boundaries; no gap filling)",
        f"Matching periods: {result.paired_count}",
        f"Excluded intervals — A: {result.excluded_a}; B: {result.excluded_b}",
        f"First matching period end: {result.first_end or 'none'}",
        f"Last matching period end: {result.last_end or 'none'}",
        "Requires comparable user-supplied price series. Historical association does not establish causation or future performance; no investment recommendation.",
    ))
