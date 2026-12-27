import unittest
from argus_assistant.recurring import potential_recurring

class RecurringTests(unittest.TestCase):
    def test_only_regular_monthly_outflows_same_account(self):
        def row(day,amount,account="a",name="Service"):
            return {"date":day,"amount":amount,"account":account,"name":name}
        rows=[row("2026-10-31","-10"),row("2026-11-30","-10"),row("2026-12-31","-10"),
              row("2026-10-31","-99","b"),row("2026-11-30","-99","b"),
              row("2026-12-31","999","b")]
        result=potential_recurring(rows,[{"id":"a","currency":"GBP"},{"id":"b","currency":"USD"}])
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]["next_estimate"],"2027-01-31")
        self.assertEqual(result[0]["currency"],"GBP")
        rows.append(row("2027-01-01","-50"))
        self.assertEqual(potential_recurring(rows,[{"id":"a","currency":"GBP"}]),[])

    def test_active_weekly_monthly_yearly_and_future_exclusion(self):
        from datetime import date
        from argus_assistant.recurring import subscription_candidates
        accounts=[{"id":"a","name":"Fixture","currency":"GBP"}]
        rows=[]
        for name,days in (
                ("Weekly",["2026-12-01","2026-12-08","2026-12-15","2026-12-22","2027-01-01"]),
                ("Monthly",["2026-10-31","2026-11-30","2026-12-26"]),
                ("Annual",["2024-12-28","2025-12-28","2026-12-26"]),
                ("Inactive",["2026-01-01","2026-02-01","2026-03-01"]),
                ("Ambiguous",["2026-12-01","2026-12-08","2026-12-15","2026-12-22","2026-12-22"])):
            rows.extend({"account":"a","name":name,"date":day,"amount":"-10"} for day in days)
        candidates=subscription_candidates(rows,accounts,date(2026,12,27))
        self.assertEqual({r["cadence"] for r in candidates},{"Weekly","Monthly","Yearly"})
        self.assertEqual(len(candidates),3)
        weekly=next(r for r in candidates if r["cadence"]=="Weekly")
        self.assertEqual(weekly["last"],"2026-12-22")
        self.assertEqual(weekly["next_estimate"],"2026-12-29")
