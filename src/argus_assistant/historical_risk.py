"""Descriptive historical constant-weight scenario, not actual portfolio returns."""
from dataclasses import dataclass
from datetime import timedelta, timezone
import math
import statistics
from .market_correlation import _returns
from .research_alignment import load_prices


@dataclass(frozen=True)
class HistoricalRisk:
    periods: int
    start: str
    end: str
    excluded: tuple[int,...]
    volatility: float
    worst: float
    lower_tail: float | None
    max_drawdown: float | None


def assess(series, weights, interval="daily"):
    if not 1<=len(series)<=5 or len(series)!=len(weights) or interval not in ("hourly","daily"):
        raise ValueError("Choose 1–5 series and a supported cadence.")
    if any(type(w) not in (float,int) or not math.isfinite(w) or not 0<w<=100 for w in weights) or not math.isclose(sum(weights),100,abs_tol=1e-6):
        raise ValueError("Positive weights must sum to 100%.")
    step=timedelta(hours=1) if interval=="hourly" else timedelta(days=1)
    returns=[]
    for rows in series:
        if not 2<=len(rows)<=10000 or any(t.utcoffset() is None or p<=0 or not math.isfinite(float(p)) for t,p in rows):
            raise ValueError("Invalid or insufficient dated prices.")
        if any(b[0]<=a[0] for a,b in zip(rows,rows[1:])):
            raise ValueError("Prices must be chronological.")
        returns.append(_returns(rows,step))
    shared=sorted(set.intersection(*(set(r) for r in returns)))
    if len(shared)<30:
        raise ValueError("At least 30 exact matching return periods are required.")
    values=[math.fsum(r[key]*weight/100 for r,weight in zip(returns,weights)) for key in shared]
    if any(not math.isfinite(v) or v<=-1 for v in values):
        raise ValueError("Invalid or extreme combined period return.")
    contiguous=all(a[1]==b[0] for a,b in zip(shared,shared[1:]))
    drawdown=None
    if contiguous:
        # Log wealth avoids overflow from long/high-growth historical series.
        wealth=peak=worst=0.0
        for period in values:
            wealth+=math.log1p(period)
            peak=max(peak,wealth)
            worst=min(worst,wealth-peak)
        drawdown=-math.expm1(worst)
    ordered=sorted(values)
    lower_tail=ordered[math.ceil(len(values)*.05)-1] if len(values)>=100 else None
    volatility=statistics.stdev(values)
    if not math.isfinite(volatility):
        raise ValueError("Extreme series cannot be summarized reliably.")
    return HistoricalRisk(len(shared),shared[0][0].astimezone(timezone.utc).isoformat(),shared[-1][1].astimezone(timezone.utc).isoformat(),
                          tuple(len(rows)-1-len(shared) for rows in series),volatility,min(values),lower_tail,drawdown)


def assess_files(paths,weights,interval):
    if len(set(paths))!=len(paths):
        raise ValueError("Select distinct price files.")
    return assess([load_prices(p) for p in paths],weights,interval)


def report(result,interval):
    return "\n".join((
        f"Matched {interval} return periods: {result.periods}",
        f"Window (UTC): {result.start} to {result.end}",
        "Excluded intervals by selected file: "+", ".join(map(str,result.excluded)),
        f"Sample volatility per period: {result.volatility:.2%}",
        f"Worst observed period return: {result.worst:.2%}",
        f"Empirical fifth-percentile return: {result.lower_tail:.2%}" if result.lower_tail is not None else "Empirical fifth-percentile return unavailable (requires 100+ matching periods).",
        f"Maximum historical drawdown: {result.max_drawdown:.2%}" if result.max_drawdown is not None else "Drawdown unavailable: gaps in matching periods.",
        "",
        "Hypothetical constant weights rebalanced each period, without costs; not actual holdings, a forecast, a probability of future loss or a recommendation.",
        "Use comparable adjusted price series in a common currency. Missing periods are excluded, not fabricated. No annualisation, taxes, dividend or FX adjustments are performed."
    ))
