"""Session-only change review for manually collected aggregate source snapshots."""
from datetime import datetime
from dataclasses import dataclass

@dataclass
class ObservationWatch:
    baseline:object
    threshold:int

    def __post_init__(self):
        if type(self.threshold) is not int or not 1<=self.threshold<=1_000_000:
            raise ValueError("Invalid absolute count threshold")

    def update(self,observations):
        for row in observations:
            if (row.metric,row.source)!=(self.baseline.metric,self.baseline.source):continue
            try:
                previous=datetime.fromisoformat(self.baseline.retrieved_at)
                current=datetime.fromisoformat(row.retrieved_at)
                if previous.tzinfo is None or current.tzinfo is None or current<=previous:continue
            except (ValueError,TypeError):continue
            old=self.baseline
            self.baseline=row
            delta=row.count-old.count
            if abs(delta)>=self.threshold:
                return f"{row.metric}: reported count changed {old.count} → {row.count} ({delta:+d}) in newly collected snapshot. Review source, timestamps and coverage; not an event or trading alert."
        return None
