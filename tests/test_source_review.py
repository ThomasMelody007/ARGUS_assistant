import unittest
from datetime import datetime,timedelta,timezone
from argus_assistant.research import Passage
from argus_assistant.source_review import review_sources

class SourceReviewTests(unittest.TestCase):
    def test_old_recent_future_and_unknown_are_not_reliability_verdicts(self):
        now=datetime(2026,1,1,tzinfo=timezone.utc)
        def p(name,days):
            return Passage(name,"line 1","evidence",(now-timedelta(days=days)).isoformat(),now.isoformat())
        report=review_sources([p("old.txt",366),p("new.txt",2),p("future.txt",-1),Passage("unknown.txt","1","text")],365,now)
        self.assertIn("older than threshold (366 days)",report)
        self.assertIn("within threshold (2 days)",report)
        self.assertIn("future timestamps",report)
        self.assertIn("freshness unknown",report)
        self.assertIn("does not prove truth",report)
        self.assertNotIn("verified reliable",report)
    def test_conflicts_and_threshold_validation(self):
        rows=[Passage("a","1","x","2020-01-01T00:00:00Z","2020-01-02T00:00:00Z"),Passage("a","2","y",None,None)]
        self.assertIn("Conflicting metadata",review_sources(rows))
        rows=[Passage("same","1","x","2020-01-01T00:00:00Z","2020-01-02T00:00:00Z","a"*64),Passage("same","2","y","2020-01-01T00:00:00Z","2020-01-02T00:00:00Z","b"*64)]
        self.assertIn("Conflicting metadata",review_sources(rows))
        self.assertIn("not proof of authenticity",review_sources(rows[:1]))
        with self.assertRaises(ValueError):review_sources(rows,0)
