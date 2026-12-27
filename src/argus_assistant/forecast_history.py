"""Opt-in encrypted archive of historical benchmark summaries, not signals."""
from datetime import datetime,timezone
import json,math,re
from .memory import MemoryStore

FIELDS=("dataset_sha256","method","input_count","input_start","input_end","train_count","calibration_count","test_count","mae","zero_return_mae","mean_return_mae","train_correlation","test_correlation","error_radius","target_coverage","observed_coverage")
CATEGORY="Historical benchmark"
LIMIT=100

def summary_from_report(report):
    summary={name:report[name] for name in FIELDS}
    if not isinstance(summary["dataset_sha256"],str) or not re.fullmatch(r"[a-f0-9]{64}",summary["dataset_sha256"]) or summary["method"]!="chronological-linear-return-v1":
        raise ValueError("Invalid benchmark provenance.")
    for name in ("input_start","input_end"):
        if datetime.fromisoformat(summary[name]).utcoffset() is None:
            raise ValueError("Invalid benchmark time.")
    if datetime.fromisoformat(summary["input_end"])<=datetime.fromisoformat(summary["input_start"]):
        raise ValueError("Invalid benchmark time range.")
    for name in ("input_count","train_count","calibration_count","test_count"):
        if type(summary[name]) is not int or not 1<=summary[name]<=20000:
            raise ValueError("Invalid benchmark observation count.")
    for name in ("mae","zero_return_mae","mean_return_mae","error_radius","target_coverage","observed_coverage","train_correlation","test_correlation"):
        value=summary[name]
        if name.endswith("correlation") and value is None:continue
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
            raise ValueError("Invalid benchmark metric.")
        if name.endswith("correlation") and not -1<=value<=1:raise ValueError("Invalid correlation.")
        if name.endswith("coverage") and not 0<=value<=1:raise ValueError("Invalid coverage.")
        if not name.endswith("correlation") and value<0:raise ValueError("Invalid negative error.")
    label=report.get("series_label","")
    if not isinstance(label,str) or len(label)>80 or any(ord(c)<32 for c in label):raise ValueError("Invalid comparison series label")
    cadence=report.get("cadence_seconds")
    if cadence is not None and (type(cadence) is not int or not 1<=cadence<=31*86400):raise ValueError("Unsupported comparison cadence")
    if label.strip():summary["series_label"]=label.strip().casefold()
    if cadence is not None:summary["cadence_seconds"]=cadence
    return summary

class ForecastHistory:
    def __init__(self,path,credentials):
        self.store=MemoryStore(path,credentials,key_name="forecast-encryption-key")

    def save(self,report,approved=False):
        if approved is not True:raise PermissionError("Explicit approval to retain benchmark summary required.")
        summary=summary_from_report(report)
        item=self.store._item(datetime.now(timezone.utc).isoformat(),json.dumps(summary,allow_nan=False),CATEGORY)
        with self.store.session() as (db,cipher):
            if db.execute("SELECT COUNT(*) FROM memories").fetchone()[0]>=LIMIT:
                raise ValueError("History is full. Remove an earlier summary before saving another.")
            for (_,encoded) in db.execute("SELECT id,ciphertext FROM memories"):
                prior=json.loads(self.store._decode(cipher,encoded)["content"])
                if prior==summary:return False
            db.execute("INSERT INTO memories VALUES (?,?)",(item["id"],self.store._encode(cipher,item)))
        return True

    def list(self):
        return [{"id":record["id"],"saved_at":record["title"],**summary_from_report(json.loads(record["content"]))} for record in self.store.list()]

    def remove(self,ident,approved=False):
        if approved is not True:raise PermissionError("Explicit history removal approval required.")
        return self.store.delete(ident)


def compare_prior(selected,records):
    """Compare disjoint input windows only, with explicit user-declared comparability."""
    label=selected.get("series_label")
    cadence=selected.get("cadence_seconds")
    if not label or not cadence or selected["test_count"]<10:
        return "Comparison unavailable: assign a common series label, fixed cadence and at least ten held-out outcomes."
    start=datetime.fromisoformat(selected["input_start"])
    earlier=[r for r in records if r.get("series_label")==label and r.get("cadence_seconds")==cadence
             and r["method"]==selected["method"] and r["test_count"]>=10
             and datetime.fromisoformat(r["input_end"])<start and r["dataset_sha256"]!=selected["dataset_sha256"]]
    if not earlier:return "No eligible disjoint earlier window with the same user-declared series and cadence."
    prior=max(earlier,key=lambda r:datetime.fromisoformat(r["input_end"]))
    if prior["zero_return_mae"]<=0 or selected["zero_return_mae"]<=0:
        return "Relative benchmark comparison undefined because a zero-return baseline has zero error."
    old=prior["mae"]/prior["zero_return_mae"]
    new=selected["mae"]/selected["zero_return_mae"]
    delta=new-old
    coverage=selected["observed_coverage"]-prior["observed_coverage"]
    flag="Review: relative error increased by at least 0.10 or empirical coverage fell by at least 10 percentage points." if delta>=.1 or coverage<=-.1 else "No configured deterioration flag on these two historical windows."
    return "\n".join((f"Earlier dataset {prior['dataset_sha256'][:12]} · ends {prior['input_end']}",
        f"MAE / zero-return baseline: {old:.3f} → {new:.3f} (lower is better)",
        f"Observed coverage: {prior['observed_coverage']:.1%} → {selected['observed_coverage']:.1%}",flag,
        "Descriptive review threshold, not statistical proof of drift or predictive ability. Series identity/comparability is declared by the user."))
